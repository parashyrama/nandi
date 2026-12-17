"""Local Bengali recording imports. Keep review notes outside model context."""
import hashlib
import os
import subprocess
import sys
import re
import threading
from pathlib import Path

from ..config import build_application_paths

LIMIT = 32 * 1024 * 1024
_busy = threading.Lock()
_words = {}
for digit, variants in enumerate((
    "শূন্য শূণ্য শুন্য জিরো zero", "এক ওয়ান ওয়ান one", "দুই টু two",
    "তিন থ্রি three", "চার ফোর four", "পাঁচ পাচ ফাইভ five", "ছয় ছয় সিক্স six",
    "সাত সেভেন seven", "আট এইট eight", "নয় নয় নাইন nine"
)):
    _words.update(dict.fromkeys(variants.split(), str(digit)))
_spoken = re.compile(r"(?<![\wঀ-৿])(" + "|".join(_words) + r")(?![\wঀ-৿])", re.I)


def normalize_digits(transcript):
    text = transcript.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
    return _spoken.sub(lambda m: _words[m[0].lower()], text)


def candidates(transcript):
    text = normalize_digits(transcript)
    previous = 0
    for match in re.finditer(r"\+?\d(?:[\s(),.\-]*\d){6,}", text):
        number = re.sub(r"\D", "", match[0])
        if number.startswith("880"):
            number = number[2:]
        context = text[max(previous, match.start()-100):match.start()]
        previous = match.end()
        context = re.split(r"নাম(?:টি)?(?=\s|[:ঃ])|[।!?\n]|\bname\b", context, flags=re.I)[-1]
        context = re.split(r"মোবাইল|ফোন|নাম্বার|নম্বর|phone|mobile|number", context, flags=re.I)[0]
        name = context.strip(" ,.:ঃ-।")
        name = re.sub(r"^(?:is|হলো|হল|হচ্ছে|আমার|আমি)\s+", "", name, flags=re.I)
        if not name or len(name.split()) > 4 or re.search(r"\d| এবং | আর ", name):
            name = "Unknown"
        flag = "Review" if re.fullmatch(r"01[3-9]\d{8}", number) else "Check digits"
        yield f"{flag} · {name} · {number}"


class WorkerError(Exception):
    """A recording failed outside the desktop process."""


def _cache():
    return build_application_paths().data_dir / "Transcription"


def _run_worker(audio, progress):
    root = Path(__file__).resolve().parents[1]
    cache = audio.parent
    runtime = cache / "audio-runtime"
    model = cache / "whisper-small"
    if not (model / "model.bin").is_file():
        model = root / "data" / "whisper-small"
    bangla = cache / "zip-bn"
    speech_lib = cache / "speech-lib"
    if ((speech_lib / "sherpa_onnx").is_dir()
            and all((bangla / name).is_file() for name in
                    ("tokens.txt", "int8/encoder.onnx", "int8/decoder.onnx", "int8/joiner.onnx"))):
        model = bangla
    elif not (model / "tokenizer.json").is_file():
        raise ImportError
    env = dict(os.environ, HF_HUB_OFFLINE="1", PYTHONDONTWRITEBYTECODE="1", OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="1")
    python = [sys.executable]
    if (runtime / "faster_whisper").is_dir():
        python = [getattr(sys, "_base_executable", sys.executable), "-S"]
        env["PYTHONPATH"] = os.pathsep.join((str(speech_lib), str(runtime)))
    script = Path(__file__).with_name("recording_worker.py")
    args = [*python, "-P", "-X", "utf8", str(script), str(audio), str(model)]
    with subprocess.Popen(args, cwd=cache, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          encoding="utf8", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as child:
        for line in child.stdout:
            if progress:
                progress(line.strip())
        code = child.wait()
    if code == 15:
        raise OverflowError
    if code == 16:
        raise ImportError
    if code:
        raise WorkerError("Speech worker stopped. Saved sections are available. Check storage and retry.")


def transcribe(body, progress=None):
    cache = _cache()
    cache.mkdir(parents=True, exist_ok=True)
    audio = cache / (hashlib.sha256(body).hexdigest()[:24] + ".audio")
    result = audio.with_suffix(".transcript")
    if not result.exists() or not result.stat().st_size:
        if progress:
            progress("Preparing local audio…")
        staging = audio.with_suffix(".upload")
        staging.write_bytes(body)
        staging.replace(audio)
        _run_worker(audio, progress)
    text = result.read_text(encoding="utf8").strip()
    if len(text) > 60 and not re.search(r"[ঀ-৿A-Za-z]", text):
        raise WorkerError("Unrecognized transcript. Check the audio and language before retrying.")
    return text


def save_note(note, transcript):
    rows = list(dict.fromkeys(candidates(transcript)))
    summary = "\n".join(rows) or "No clear number. Review transcript."
    note.parent.mkdir(parents=True, exist_ok=True)
    temp = note.with_suffix(".tmp")
    temp.write_text(f"Verify names and numbers before follow-up\n{summary}\n\n{transcript}", encoding="utf-8")
    temp.replace(note)


def import_recording(folder, stream, size, *, progress=None):
    if not _busy.acquire(blocking=False):
        return {"error": "Desktop busy. Retry after the current recording."}
    try:
        body = stream.read(size)
        if len(body) != size:
            return {"error": "Incomplete recording. Retry."}
        note = folder / ("follow-up-" + hashlib.sha256(body).hexdigest()[:24] + ".txt")
        if not note.exists():
            transcript = transcribe(body, progress) if progress else transcribe(body)
            if not transcript:
                return {"error": "No speech detected. Nothing saved."}
            save_note(note, transcript)
        return {"note": note.name, "review": note.read_text(encoding="utf-8")[:12000]}
    except WorkerError as exc:
        return {"error": str(exc)}
    except OSError:
        return {"error": "Storage unavailable. Check the PC drives and retry."}
    except ImportError:
        return {"error": "Desktop needs faster-whisper and the local small model."}
    except OverflowError:
        return {"error": "Choose a recording under 15 minutes."}
    except Exception:
        return {"error": "Desktop import failed. Check audio format, local model and storage."}
    finally:
        _busy.release()

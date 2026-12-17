"""Offline recording decoder. Run separately so native faults cannot unwind Qt."""
import hashlib
import io
import os
from pathlib import Path
import sys


def write_text(path, text):
    temporary = path.with_suffix(".part")
    with temporary.open("w", encoding="utf8") as output:
        output.write(text)
        output.flush()
        os.fsync(output.fileno())
    temporary.replace(path)


def decode(path, model_dir):
    import av
    import numpy as np


    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest()[:24] != path.stem:
        raise ValueError("Invalid recording checksum")
    rate = 16000
    with av.open(io.BytesIO(data), options={"protocol_whitelist": "NONE"}) as media:
        converter = av.AudioResampler(format="s16", layout="mono", rate=rate)
        samples = bytearray()
        for frame in media.decode(audio=0):
            for chunk in converter.resample(frame):
                samples.extend(chunk.to_ndarray().tobytes())
            if len(samples) > 2 * rate * 900:
                raise OverflowError
        for chunk in converter.resample(None):
            samples.extend(chunk.to_ndarray().tobytes())
    audio = np.frombuffer(samples, dtype=np.int16).astype(np.float32) / 32768
    if len(audio) > rate * 900:
        raise OverflowError
    print("Loading offline model", flush=True)
    bangla = model_dir.name == "zip-bn"
    if bangla:
        import sherpa_onnx
        model = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=str(model_dir / "int8/encoder.onnx"), decoder=str(model_dir / "int8/decoder.onnx"),
            joiner=str(model_dir / "int8/joiner.onnx"), tokens=str(model_dir / "tokens.txt"),
            num_threads=2, sample_rate=rate, feature_dim=80, decoding_method="modified_beam_search",
            max_active_paths=4)
    else:
        from faster_whisper import WhisperModel
        model = WhisperModel(str(model_dir), device="cpu", compute_type="int8", cpu_threads=2,
                             local_files_only=True)
    folder = path.with_suffix(".bangla" if bangla else ".whisper")
    folder.mkdir(exist_ok=True)
    parts = []
    step = 30 * rate
    total = (len(audio) + rate - 1) // rate
    for i in range(0, len(audio), step):
        part = folder / f"{i // step:03}.txt"
        end = min(i + step, len(audio))
        if not part.exists():
            if np.max(np.abs(audio[i:end])) < 0.0005:
                text = ""
            elif bangla:
                stream = model.create_stream()
                stream.accept_waveform(rate, audio[i:end])
                model.decode_stream(stream)
                text = stream.result.text.strip()
            else:
                segments, _ = model.transcribe(audio[i:end], language="bn", beam_size=1,
                    temperature=0, condition_on_previous_text=False, vad_filter=True)
                text = " ".join(segment.text.strip() for segment in segments).strip()
            write_text(part, text)
        parts.append(part.read_text(encoding="utf8"))
        elapsed = (end + rate - 1) // rate
        print(f"Audio {elapsed // 60}:{elapsed % 60:02d} of {total // 60}:{total % 60:02d}", flush=True)
    write_text(path.with_suffix(".transcript"), "\n".join(filter(None, parts)))


if __name__ == "__main__":
    try:
        decode(Path(sys.argv[1]), Path(sys.argv[2]))
    except OverflowError:
        sys.exit(15)
    except ImportError:
        sys.exit(16)

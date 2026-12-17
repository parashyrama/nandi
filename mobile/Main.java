package org.nandi.voice;

import android.app.Activity;
import android.content.*;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.os.Bundle;
import android.security.keystore.*;
import android.speech.RecognizerIntent;
import android.speech.tts.TextToSpeech;
import android.util.Base64;
import android.view.WindowInsets;
import android.webkit.*;
import java.io.*;
import java.net.URL;
import java.security.KeyStore;
import java.util.*;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import javax.net.ssl.*;
import java.security.cert.X509Certificate;
import java.security.cert.CertificateException;
import java.security.MessageDigest;
import org.json.*;

public class Main extends Activity {
    WebView page;
    SQLiteDatabase db;
    TextToSpeech voice;
    volatile boolean ready;
    volatile boolean foreground;
    volatile String activity="idle";
    final android.os.Handler timer=new android.os.Handler(android.os.Looper.getMainLooper());
    final Runnable heartbeat=new Runnable(){
        public void run(){
            if(foreground || !"idle".equals(activity)){
                if(paired())memory("ping","",-1);
                timer.postDelayed(this,5000);
            }
        }
    };

    @JavascriptInterface public String deviceName(){
        String name=android.provider.Settings.Global.getString(getContentResolver(),"device_name");
        return name==null || name.trim().isEmpty()?android.os.Build.MODEL:name.trim();
    }
    private void phase(String value){
        activity=value;
        timer.post(()->{
            timer.removeCallbacks(heartbeat);
            if(!isDestroyed())heartbeat.run();
        });
    }
    protected void onResume(){
        super.onResume();
        foreground=true;
        timer.removeCallbacks(heartbeat);
        heartbeat.run();
    }
    protected void onPause(){
        foreground=false;
        super.onPause();
    }
    static final String ALIAS = "nandi.voice.token";

    public void onCreate(Bundle state) {
        super.onCreate(state);
        db = openOrCreateDatabase("voice.db", MODE_PRIVATE, null);
        db.execSQL("CREATE TABLE IF NOT EXISTS chat(id INTEGER PRIMARY KEY, body TEXT NOT NULL)");
        voice = new TextToSpeech(this, status -> ready = status == TextToSpeech.SUCCESS);
        voice.setOnUtteranceProgressListener(new android.speech.tts.UtteranceProgressListener(){
            public void onStart(String id){phase("speaking");}
            public void onDone(String id){finishSpeech();}
            public void onError(String id){finishSpeech();}
            public void onStop(String id,boolean interrupted){finishSpeech();}
            private void finishSpeech(){if("speaking".equals(activity))phase("idle");}
        });
        page = new WebView(this);
        page.setBackgroundColor(0xff101c20);
        page.setOnApplyWindowInsetsListener((v,i) -> {
            v.setPadding(i.getSystemWindowInsetLeft(), i.getSystemWindowInsetTop(),
                         i.getSystemWindowInsetRight(), i.getSystemWindowInsetBottom());
            return i;
        });
        WebSettings settings = page.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setBlockNetworkLoads(true);
        page.setWebViewClient(new WebViewClient(){
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r){return true;}
        });
        page.addJavascriptInterface(this, "Phone");
        setContentView(page);
        page.loadUrl("file:///android_asset/index.html");
    }

    private void event(String type, String value) {
        runOnUiThread(() -> {
            if (!isDestroyed()) page.evaluateJavascript("receive("+JSONObject.quote(type)+","+JSONObject.quote(value)+")",null);
        });
    }

    @JavascriptInterface public void listen(String lang) {
        runOnUiThread(() -> {
            voice.stop();
            Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            i.putExtra(RecognizerIntent.EXTRA_LANGUAGE,lang);
            try {phase("listening");startActivityForResult(i,1);}
            catch(ActivityNotFoundException e){phase("idle");event("error","Install a speech recognition service or type instead.");}
        });
    }

    protected void onActivityResult(int code,int result,Intent data) {
        super.onActivityResult(code,result,data);
        if(code==3){
            if(result==RESULT_OK && data!=null && data.getData()!=null){
                android.net.Uri uri=data.getData();
                event("recording","working");
                new Thread(()->{
                    try(InputStream input=getContentResolver().openInputStream(uri)){
                        ByteArrayOutputStream bytes=new ByteArrayOutputStream();
                        byte[] buffer=new byte[32768];
                        int count;
                        while((count=input.read(buffer))!=-1){
                            if(bytes.size()+count>32*1024*1024){
                                event("recording","large");
                                return;
                            }
                            bytes.write(buffer,0,count);
                        }
                        if(bytes.size()==0)throw new IOException();
                        request("recording-inbox","",0,bytes.toByteArray());
                    }catch(Exception e){event("recording","unreadable");}
                }).start();
            }else event("recording","cancel");
            return;
        }
        if(code==2){
            if(result==RESULT_OK && data!=null && data.getData()!=null){
                android.net.Uri destination=data.getData();
                new Thread(()->{
                    try(Writer out=new BufferedWriter(new OutputStreamWriter(
                            getContentResolver().openOutputStream(destination,"wt"),"UTF-8"))){
                        writeChat(out,false);
                    }catch(Exception e){event("notice","Could not save chat.");return;}
                    event("notice","Chat saved as text.");
                }).start();
            }
            return;
        }
        if(code!=1)return;
        phase("idle");
        List<String> words = data==null?null:data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
        if(result==RESULT_OK && words!=null && !words.isEmpty())event("heard",words.get(0));
        else event("error","Listening stopped. Tap the microphone to retry.");
    }

    @JavascriptInterface public void stop(){voice.stop();}
    @JavascriptInterface public void speak(String text,String lang){
        if(!ready || voice.setLanguage(Locale.forLanguageTag(lang))<0 ||
           voice.speak(text.substring(0,Math.min(3900,text.length())),TextToSpeech.QUEUE_FLUSH,null,"reply")==TextToSpeech.ERROR)
            event("error","Voice unavailable. Check your Android speech settings.");
    }

    @JavascriptInterface public String history(){
        try(Cursor c=db.rawQuery("SELECT body FROM (SELECT id,body FROM chat ORDER BY id DESC LIMIT 100) ORDER BY id",null)){
            StringJoiner rows=new StringJoiner(",","[","]");
            while(c.moveToNext())rows.add(c.getString(0));
            return rows.toString();
        }
    }
    @JavascriptInterface public void append(String row){
        db.execSQL("INSERT INTO chat(body) VALUES(?)",new Object[]{row});

    }
    @JavascriptInterface public void clearHistory(){db.delete("chat",null,null);}

    private void writeChat(Writer out,boolean clipboard) throws Exception {
        try(Cursor cursor=db.rawQuery("SELECT body FROM chat ORDER BY id",null)){
            long size=0;
            while(cursor.moveToNext()){
                JSONObject row=new JSONObject(cursor.getString(0));
                String block=(cursor.isFirst()?"":"\n\n")+
                    ("user".equals(row.getString("role"))?"You: ":"Nandi: ")+row.getString("content");
                size+=block.length();
                if(clipboard && size>180000)throw new IOException("Clipboard limit");
                out.write(block);
            }
        }
    }

    @JavascriptInterface public void copyChat(){
        StringWriter out=new StringWriter();
        try{writeChat(out,true);}
        catch(Exception e){event("notice","Chat too large to copy. Use Settings > Save chat as TXT.");return;}
        if(out.getBuffer().length()==0){event("notice","No messages to copy.");return;}
        runOnUiThread(()->{
            try{
                ClipboardManager clipboard=getSystemService(ClipboardManager.class);
                ClipData clip=ClipData.newPlainText("Nandi chat",out.toString());
                android.os.PersistableBundle flags=new android.os.PersistableBundle();
                flags.putBoolean("android.content.extra.IS_SENSITIVE",true);
                clip.getDescription().setExtras(flags);
                clipboard.setPrimaryClip(clip);
                event("notice","Whole chat copied.");
            }catch(RuntimeException e){event("notice","Copy failed. Use Settings > Save chat as TXT.");}
        });
    }

    @JavascriptInterface public void exportChat(){
        runOnUiThread(()->{
            Intent save=new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                .setType("text/plain").putExtra(Intent.EXTRA_TITLE,"Nandi-chat.txt");
            try{startActivityForResult(save,2);}
            catch(ActivityNotFoundException e){event("notice","No document picker available.");}
        });
    }

    private SecretKey secret() throws Exception {
        KeyStore ks=KeyStore.getInstance("AndroidKeyStore");
        ks.load(null);
        if(ks.containsAlias(ALIAS))return (SecretKey)ks.getKey(ALIAS,null);
        KeyGenerator gen=KeyGenerator.getInstance("AES","AndroidKeyStore");
        gen.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes("GCM").setEncryptionPaddings("NoPadding").build());
        return gen.generateKey();
    }
    @JavascriptInterface public boolean configured(){return getPreferences(0).contains("token");}
    @JavascriptInterface public boolean save(String key){return encrypt(getPreferences(0),key);}
    private boolean encrypt(SharedPreferences prefs,String key){
        try{
            if(key.isEmpty())return prefs.edit().clear().commit();
            Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.ENCRYPT_MODE,secret());
            return prefs.edit().putString("iv",Base64.encodeToString(c.getIV(),2))
                .putString("token",Base64.encodeToString(c.doFinal(key.getBytes("UTF-8")),2)).commit();
        }catch(Exception e){return false;}
    }
    private String token() throws Exception {return decrypt(getPreferences(0));}
    private String decrypt(SharedPreferences prefs) throws Exception {
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.DECRYPT_MODE,secret(),new GCMParameterSpec(128,Base64.decode(prefs.getString("iv",""),2)));
        return new String(c.doFinal(Base64.decode(prefs.getString("token",""),2)),"UTF-8");
    }


    private SharedPreferences link(){return getSharedPreferences("desktop",0);}
    @JavascriptInterface public boolean paired(){return link().contains("token");}
    @JavascriptInterface public boolean pair(String code){
        if(code.isEmpty())return encrypt(link(),"");
        if(!code.matches("(10[.]|192[.]168[.]|172[.](1[6-9]|2[0-9]|3[01])[.]).*"))return false;
        if(!code.matches("([0-9]{1,3}[.]){4}[A-Za-z0-9_-]{22}[.][A-Za-z0-9_-]{22}"))return false;
        return encrypt(link(),code);
    }
    @JavascriptInterface public void pickRecording(){
        runOnUiThread(()->{
            Intent picker=new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("audio/*")
                .addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_LOCAL_ONLY,true);
            try{startActivityForResult(picker,3);}
            catch(ActivityNotFoundException e){event("recording","unreadable");}
        });
    }

    @JavascriptInterface public void memory(String operation,String text,int id){
        if(!Arrays.asList("ping","search","save","pair","recording-status").contains(operation))return;
        request(operation,text,id,null);
    }

    private void request(String operation,String text,int id,byte[] audio){
        new Thread(()->{
            HttpsURLConnection conn=null;
            String result="offline";
            try{
                boolean pairing="pair".equals(operation);
                String[] parts=(pairing?Desktop.ADDRESS:decrypt(link())).split("[.]");
                String host=String.join(".",Arrays.copyOf(parts,4));
                SSLContext context=SSLContext.getInstance("TLS");
                context.init(null,new TrustManager[]{new X509TrustManager(){
                    public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
                    public void checkClientTrusted(X509Certificate[] chain,String type)throws CertificateException{
                        throw new CertificateException();
                    }
                    public void checkServerTrusted(X509Certificate[] chain,String type)throws CertificateException{
                        try{
                            chain[0].checkValidity();
                            byte[] hash=MessageDigest.getInstance("SHA-256").digest(chain[0].getEncoded());
                            if(!MessageDigest.isEqual(Arrays.copyOf(hash,16),Base64.decode(parts[4],11)))
                                throw new CertificateException();
                        }catch(Exception e){throw new CertificateException(e);}
                    }
                }},null);
                conn=(HttpsURLConnection)new URL("https://"+host+":18462/"+operation).openConnection(java.net.Proxy.NO_PROXY);
                conn.setSSLSocketFactory(context.getSocketFactory());
                // The paired certificate fingerprint authenticates this LAN endpoint.
                conn.setHostnameVerifier((name,session)->host.equals(name));
                conn.setInstanceFollowRedirects(false);
                conn.setConnectTimeout(1800);
                conn.setReadTimeout(audio==null?4500:1800000);
                conn.setRequestMethod("POST");
                conn.setDoOutput(true);
                if(!pairing)conn.setRequestProperty("Authorization","Bearer "+parts[5]);
                conn.setRequestProperty("Content-Type",audio==null?"application/json":"application/octet-stream");
                if(audio!=null)conn.setFixedLengthStreamingMode(audio.length);
                try(OutputStream out=conn.getOutputStream()){
                    if(audio!=null)out.write(audio);
                    else out.write(new JSONObject().put("text",text).put("device",deviceName()).put("activity",activity).toString().getBytes("UTF-8"));
                }
                if(audio!=null)event("recording","sent");
                int status=conn.getResponseCode();
                if(status==200){
                    try(BufferedReader in=new BufferedReader(new InputStreamReader(conn.getInputStream(),"UTF-8"))){
                        result=in.readLine();
                        if(pairing){
                            JSONObject reply=new JSONObject(result);
                            String token=reply.getString("token");
                            reply.remove("token");
                            result=pair(Desktop.ADDRESS+"."+token)?reply.toString():"failed";
                        }
                    }
                }else result=status==403?"revoked":"failed";
            }catch(Exception e){result="offline";}
            finally{if(conn!=null)conn.disconnect();}
            if(audio!=null)event("recording",result);
            else if(id==-1){
                if(paired())event("presence",result);
            }else event("memory",id+":"+result);
        }).start();
    }

    @JavascriptInterface public void send(String body){
        phase("thinking");
        new Thread(()->{
            HttpsURLConnection conn=null;
            try{
                conn=(HttpsURLConnection)new URL("https://api.vibi.top/v1/responses").openConnection();
                conn.setInstanceFollowRedirects(false);
                conn.setConnectTimeout(15000);
                conn.setReadTimeout(100000);
                conn.setRequestMethod("POST");
                conn.setDoOutput(true);
                conn.setRequestProperty("Authorization","Bearer "+token());
                conn.setRequestProperty("Content-Type","application/json");
                try(OutputStream out=conn.getOutputStream()){out.write(body.getBytes("UTF-8"));}
                int status=conn.getResponseCode();
                if(status!=200){event("http",""+status);return;}
                StringBuilder response=new StringBuilder();
                try(BufferedReader in=new BufferedReader(new InputStreamReader(conn.getInputStream(),"UTF-8"))){
                    String line;
                    while((line=in.readLine())!=null)response.append(line).append("\n");
                }
                event("reply",response.toString());
            }catch(Exception e){event("error","Request failed. Check your connection and saved key.");}
            finally{if(conn!=null)conn.disconnect();if("thinking".equals(activity))phase("idle");}
        }).start();
    }
    protected void onDestroy(){
        timer.removeCallbacks(heartbeat);
        voice.shutdown();
        page.destroy();
        db.close();
        super.onDestroy();
    }
}

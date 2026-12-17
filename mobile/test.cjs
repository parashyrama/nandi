const fs=require('fs'),vm=require('vm'),assert=require('assert')
const source=fs.readFileSync('mobile/assets/index.html','utf8').split('<script>')[1].split('</script>')[0]
const elements={}, rows=[]
let sent,spoken
const phone={history:()=>'[]',configured:()=>true,append:x=>rows.push(JSON.parse(x)),send:x=>sent=JSON.parse(x),stop(){},speak:x=>spoken=x}
const ctx={window:{Phone:phone},document:{getElementById:id=>elements[id]??={style:{},checked:true,querySelectorAll:()=>[],appendChild(){}},createElement:()=>({})}}
vm.runInNewContext(source,ctx)
ctx.receive('heard','hello')
assert.equal(sent.input[0].content,'hello')
ctx.receive('reply','data: '+JSON.stringify({type:'response.completed',response:{output:[{content:[{text:'Hello!'}]}]}})+'\n')
assert.equal(spoken,'Hello!')
assert.equal(rows.length,2)
ctx.receive('heard','second')
assert.equal(sent.input.length,3)
ctx.receive('http','401')
assert.equal(elements.draft.value,'second')
assert.equal(elements.mic.disabled,false)
console.log('Voice, streaming, context, auth failure OK')
async function memoryTests(){
 phone.paired=()=>true
 ctx.setTimeout=setTimeout
 ctx.clearTimeout=clearTimeout
 phone.memory=(op,text,id)=>ctx.receive('memory',id+':'+JSON.stringify({hits:[{text:'Aurora likes tea'}]}))
 elements.draft.value='What about Aurora?'
 await ctx.sendMessage()
 assert(sent.input.at(-1).content.includes('Aurora likes tea'))
 assert.equal(rows.at(-1).content,'What about Aurora?')
 ctx.receive('reply','{"output_text":"Tea"}')
 phone.memory=(op,text,id)=>ctx.receive('memory',id+':offline')
 elements.draft.value='new question'
 await ctx.sendMessage()
 assert.equal(sent.input.at(-1).content,'new question')
 assert(!JSON.stringify(sent).includes('Aurora likes tea'))
 console.log('Memory retrieval and offline fallback OK')
}
memoryTests().catch(e=>{console.error(e);process.exitCode=1})
async function copyTests(){
 const sample=Array.from({length:125},(_,i)=>({role:i%2?'assistant':'user',content:'Line '+i+'\nবাংলা'}))
 const fields={}
 let copied=''
 const browser={window:{},navigator:{clipboard:{writeText:async text=>{copied=text}}},
 document:{getElementById:id=>fields[id]??={style:{},checked:true,querySelectorAll:()=>[],appendChild(){}},createElement:()=>({})}}
 vm.runInNewContext(source,browser)
 for(const row of sample)browser.add(row.role,row.content)
 await fields.copy.onclick()
 assert.equal(copied,sample.map(row=>(row.role==='user'?'You: ':'Nandi: ')+row.content).join('\n\n'))
 let count=0
 phone.copyChat=()=>count++
 phone.exportChat=()=>count++
 await elements.copy.onclick()
 elements.export.onclick()
 assert.equal(count,2)
 console.log('125-message copy, Unicode and Android button dispatch OK')
}
copyTests().catch(e=>{console.error(e);process.exitCode=1})
function presenceTests(){
 const ui={}
 let timeout
 const native={...phone,deviceName:()=>'Test Phone',paired:()=>true,memory:()=>{}}
 const env={window:{Phone:native},setTimeout:(fn,ms)=>{if(ms===16000)timeout=fn},clearTimeout:()=>{},
 document:{addEventListener(){},getElementById:id=>ui[id]??={style:{},checked:true,querySelectorAll:()=>[],appendChild(){}},createElement:()=>({})}}
 vm.runInNewContext(source,env)
 assert(!ui.signal.textContent.includes('connected'))
 env.receive('presence',JSON.stringify({desktop:'Office PC'}))
 assert(ui.signal.textContent.includes('connected'))
 assert(ui.names.textContent.includes('Test Phone')&&ui.names.textContent.includes('Office PC'))
 timeout()
 assert(ui.signal.textContent.includes('offline'))
 env.receive('presence','revoked')
 assert(ui.signal.textContent.includes('rejected'))
 console.log('Named connection, timeout and rejection OK')
}
presenceTests()
{
 const before=rows.length, previous=sent
 let picked=false
 phone.paired=()=>true
 phone.pickRecording=()=>{picked=true}
 elements.recording.onclick()
 assert(picked)
 ctx.receive('recording','working')
 assert(elements.recording.disabled)
 ctx.receive('recording',JSON.stringify({note:'test.txt',review:'Review · রিনা'}))
 assert(elements.review.textContent.includes('রিনা'))
 assert(!elements.recording.disabled)
 assert.equal(rows.length,before)
 assert.strictEqual(sent,previous)
 console.log('Recording review stays outside chat OK')
}
ctx.receive('recording','sent')
assert(elements.recording.disabled)
assert(elements.review.textContent.includes('Waiting'))
ctx.receive('recording',JSON.stringify({error:'Desktop needs faster-whisper and the local small model.'}))
assert(!elements.recording.disabled)
assert(elements.review.textContent.includes('PC received'))
assert(elements.review.textContent.includes('Nothing saved'))
ctx.receive('recording','offline')
assert(elements.review.textContent.includes('No confirmation'))
ctx.receive('recording','sent')
assert(!elements.transfer.hidden)
assert(!elements.review.textContent.includes('You can close'))
ctx.setTimeout=()=>1
ctx.receive('recording',JSON.stringify({job:'demo',state:'queued'}))
assert(elements.review.textContent.includes('You can close'))
assert(!elements.recording.disabled)
ctx.displayJob({job:'demo',state:'transcribing'})
assert(!elements.transfer.hidden)
ctx.displayJob({job:'demo',state:'ready',review:'Sample transcript'})
assert(elements.transfer.hidden)
assert(elements.review.textContent.includes('Sample transcript'))

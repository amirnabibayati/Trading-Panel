const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict')
const ctx={}
vm.runInNewContext(fs.readFileSync('live.js','utf8').match(/function createExitSpeaker[\s\S]*?(?=const announceExits)/)[0],ctx)
const lines=[],update=ctx.createExitSpeaker(t=>lines.push(t))
const a={id:'599',plan:{i:0}},b={id:'601',plan:{i:1}},c={id:'603',plan:{i:2}}
const state={binding:'demo',rows:[c,b,a,{id:'old',end:1}]}
update(state);assert.equal(lines.length,0)
Object.assign(b,{end:2,pnl:-3,exitReason:'Stop loss'})
Object.assign(c,{end:2,pnl:-2.99,exitReason:'Stop loss'})
update(state);update(state)
assert.deepEqual(lines,['Position 2. Stop loss hit. Loss 3.00 dollars.','Position 3. Stop loss hit. Loss 2.99 dollars.'])
Object.assign(a,{end:3,pnl:4,exitReason:'Take profit'})
update(state);update({...state,binding:'other'})
assert.equal(lines.length,3);assert.match(lines[2],/Take profit hit/)
console.log(lines)

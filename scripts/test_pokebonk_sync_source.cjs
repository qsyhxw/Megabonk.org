const assert=require('node:assert/strict'),{inspect,fingerprint,adapt,valuesPresent,selectChunks}=require('./pokebonk_sync_source.cjs');
const f=s=>fingerprint(inspect(s).funcs[0]);assert.equal(f('function aa(a){return a.armor+4}'),f('function zz(b){return b.armor+4}'));assert.notEqual(f('function aa(a){return a.armor+4}'),f('function zz(b){return b.armor+5}'));assert.notEqual(f('function aa(a){return a.armor+4}'),f('function zz(b){return b.damage+4}'));assert.throws(()=>adapt('function a(x){return x+1}',{base:'unmatched'}),/requires review/);const v=s=>fingerprint(inspect(s).funcs[0]);
const src1='var A=0.6;function mech(e){return e*0.6}';
assert.ok(valuesPresent([src1],{mech:[0.6]}));
assert.ok(valuesPresent(['var Q=0.6;function zz(e){return e*0.6}'],{mech:[0.6]}));
assert.equal(valuesPresent(['var A=0.7;function mech(e){return e*0.6}'],{mech:[0.6]}),false);
assert.equal(valuesPresent(['var A=0.6;function mech(e){return e*0.7}'],{mech:[0.7]}),false);
// Verify split-chunk selection (0.11.x layout where engine, db, abilities and split config live in separate chunks).
const splitPool=new Map([
 ['lab-aaa-mx123456.js','const L=[{id:`slot-move`,max:1}];'],
 ['league-bbb-mx123456.js','const P=[{id:1,role:`x`,kit:[`vine-whip`],challenge:{goal:2}},{id:151,kit:[`psychic`],challenge:{counter:`kantoLeague`,goal:78}}];'],
 ['items-ccc-mx123456.js','const I=[{key:`quick-powder`,rarity:0,mods:[{stat:`hp`,add:1}]}];'],
 ['moves-ddd-mx123456.js','const A={bolt:{stats:[`dmg`]}},B={normal:{label:`a`},fairy:{label:`b`}};'],
 ['dexmoves-eee-mx123456.js','// UI chunk referencing movesByKey and photosynthesis'],
 ['sprites-fff-mx123456.js','const db=new class{constructor(){this[`movesByKey`]=new Map}};'],
 ['boss-ggg-mx123456.js','const s={shieldMax:0,megaCrit:0};'],
 ['buildplan-hhh-mx123456.js','const ab={photosynthesis:{name:`x`}}; // also movesByKey'],
 ['maint-iii-mx123456.js','const n=[{version:`0.11.1`,build:`mx123456`,notes:[]}];'],
]);
const sel=selectChunks(splitPool);
assert.equal(sel.labName,'lab-aaa-mx123456.js');
assert.deepEqual([...sel.configMap.keys()].sort(),['items-ccc-mx123456.js','lab-aaa-mx123456.js','league-bbb-mx123456.js']);
assert.equal(sel.engineName,'moves-ddd-mx123456.js');
assert.equal(sel.dbName,'sprites-fff-mx123456.js');
assert.equal(sel.abilitiesName,'buildplan-hhh-mx123456.js');
assert.equal(sel.newsName,'maint-iii-mx123456.js');
// Verify adapt supports externalDb while still failing closed when db is missing and externalDb is false.
const engSrc='function rt(id){return id}const AR={bolt:{stats:[1]}},AL={normal:{label:`a`},fairy:{label:`b`}};';
const rtFp=f('function rt(id){return id}');
assert.throws(()=>adapt(engSrc,{runtime:rtFp},null,[]),/Database adapter changed/);
const patchedExt=adapt(engSrc,{runtime:rtFp},null,[],{externalDb:true});
assert.ok(patchedExt.includes('rt as sync_runtime')&&patchedExt.includes('AR as sync_arches')&&patchedExt.includes('AL as sync_alpha')&&!patchedExt.includes('sync_db'));
console.log('PASS identifier renaming, constant/property changes, split-chunk selection and missing-mechanic fail-closed adapter');

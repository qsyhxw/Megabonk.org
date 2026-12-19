/* Public-source adapter. Runs without repository credentials or a game login. */
const fs=require('node:fs'),crypto=require('node:crypto'),acorn=require('acorn');
const hash=s=>crypto.createHash('sha256').update(s).digest('hex');
function walk(n,fn){if(!n||typeof n!=='object')return;fn(n);for(const v of Object.values(n))if(Array.isArray(v))v.forEach(x=>walk(x,fn));else if(v&&typeof v==='object')walk(v,fn)}
function fingerprint(node){const names=new Map();function clean(n,parent,key){if(!n||typeof n!=='object')return n;if(Array.isArray(n))return n.map(x=>clean(x,parent,key));const out={};for(const[k,v]of Object.entries(n)){if(['start','end','raw'].includes(k))continue;if(n.type==='Identifier'&&k==='name'){const property=(parent?.type==='MemberExpression'&&key==='property'&&!parent.computed)||(parent?.type==='Property'&&key==='key'&&!parent.computed);if(property)out[k]=/^\$[a-z0-9]{3,12}$/.test(v)?'$obf':v;else{if(!names.has(v))names.set(v,'v'+names.size);out[k]=names.get(v)}}else out[k]=clean(v,n,k)}return out}return hash(JSON.stringify(clean(node)))}
function inspect(source){const ast=acorn.parse(source,{ecmaVersion:'latest',sourceType:'module'});return{ast,funcs:ast.body.filter(n=>n.type==='FunctionDeclaration'),vars:ast.body.filter(n=>n.type==='VariableDeclaration').flatMap(n=>n.declarations)}}
function baseline(source){const x=inspect(source),symbols={base:'Ob',groups:'kb',caps:'jb',roll:'nb',upgrade:'rb',runtime:'Jy',alphaMods:'Zg',archetype:'qy',status:'yy',packet:'wb'};return Object.fromEntries(Object.entries(symbols).map(([key,name])=>{const f=x.funcs.find(n=>n.id?.name===name);if(!f)throw Error('Missing reviewed function '+name);return[key,fingerprint(f)]}))}
// 0.10.x 起战斗机制分散在多个分包（stats/moves）：按指纹在全部分包里唯一定位
function locate(mods,digest){const hits=[];for(const m of mods)for(const n of m.funcs)if(fingerprint(n)===digest)hits.push({f:n,x:m});return hits}
function primitives(source,expected,extras=[]){const mods=[inspect(source),...extras.map(inspect)],out={};for(const[key,digest]of Object.entries(expected)){const hits=locate(mods,digest);if(!hits.length)throw Error('Missing mechanic '+key);const f=hits[0].f,x=hits[0].x;const names=new Set();walk(f,n=>{if(n.type==='Identifier')names.add(n.name)});const bound=new Set();for(const param of f.params)walk(param,n=>{if(n.type==='Identifier')bound.add(n.name)});walk(f.body,n=>{if(n.type==='VariableDeclarator')walk(n.id,z=>{if(z.type==='Identifier')bound.add(z.name)})});for(const name of bound)names.delete(name);out[key]=x.vars.filter(v=>names.has(v.id?.name)&&v.init?.type==='Literal'&&typeof v.init.value==='number').map(v=>v.init.value).sort((a,b)=>a-b)}return out}
// 按值匹配：审核过的每个常数值，必须仍以模块级数字常量的形式存在于本版本的分包中。
// 不按变量名取值：构建压缩器会对变量重新编号，名字随构建变化，值本身不变即视为通过。
function numericValues(src){const x=inspect(src);return x.vars.filter(v=>v.init&&v.init.type==='Literal'&&typeof v.init.value==='number').map(v=>v.init.value)}
function valuesPresent(sources,expected){const have=new Set(sources.flatMap(numericValues));return Object.values(expected).every(arr=>arr.every(v=>have.has(v)))}
function adapt(source,expected,primitiveExpected,extras=[],opts={}){if(primitiveExpected&&!valuesPresent([source,...extras],primitiveExpected))throw Error('Mechanic constants require review');const x=inspect(source),mods=[x,...extras.map(inspect)],found={};for(const[key,digest]of Object.entries(expected)){const matches=locate(mods,digest);if(matches.length!==1)throw Error('Mechanic adapter requires review: '+key);found[key]=matches[0].f.id.name}
 if(locate([x],expected.runtime).length!==1)throw Error('Runtime moved out of engine chunk');
 const objectWith=key=>{const matches=x.vars.filter(n=>n.init?.type==='ObjectExpression'&&n.init.properties.some(p=>(p.key?.name||p.key?.value)===key&&(key!=='bolt'||p.value?.properties?.some(k=>(k.key?.name||k.key?.value)==='stats'))));if(matches.length!==1)throw Error('Ambiguous source object '+key);return matches[0].id.name};
 const exports={runtime:found.runtime,arches:objectWith('bolt')};
 if(!opts.externalDb){const db=x.vars.filter(n=>n.init?.type==='NewExpression'&&source.slice(n.init.start,n.init.end).includes('`movesByKey`'));if(db.length!==1)throw Error('Database adapter changed');exports.db=db[0].id.name;}
 const boots=x.ast.body.filter(n=>n.type==='ExpressionStatement'&&/await new \w+\(\)\.boot\(\)/.test(source.slice(n.start,n.end)));if(boots.length>1)throw Error('Boot boundary changed');
 const b=boots[0],patched=b?source.slice(0,b.start)+source.slice(b.end):source;
 // "normal" occurs in other literal dictionaries; use the object that also has fairy modifiers.
 const alpha=x.vars.filter(n=>n.init?.type==='ObjectExpression'&&/normal:\{label:/.test(source.slice(n.init.start,n.init.end))&&/fairy:\{label:/.test(source.slice(n.init.start,n.init.end)));if(alpha.length!==1)throw Error('Alpha adapter changed');exports.alpha=alpha[0].id.name;
 return patched+'\nexport{'+Object.entries(exports).map(([k,v])=>v+' as sync_'+k).join(',')+'};';}
function selectChunks(pool){
 const only=(test,label)=>{const xs=[...pool].filter(([,t])=>test(t));if(xs.length!==1)throw Error(`Missing ${label} (${xs.length} matches)`);return xs[0]};
 const [labName,labSource]=only(t=>/id:[`'"]slot-move[`'"]/.test(t),'Lab configuration');
 const [leagueName,leagueSource]=only(t=>/kit:\[/.test(t)&&/challenge:/.test(t)&&/\bid:151\b/.test(t)&&t.includes('vine-whip'),'League configuration');
 const [itemsName,itemsSource]=only(t=>t.includes('quick-powder')&&/rarity:\d/.test(t)&&/mods:\[/.test(t),'items configuration');
 const configMap=new Map([[labName,labSource],[leagueName,leagueSource],[itemsName,itemsSource]]);
 const [engineName,engineSource]=only(t=>/normal:\{label:/.test(t)&&/fairy:\{label:/.test(t)&&/bolt:\{[^}]*stats:\[/.test(t),'engine');
 const [dbName]=only(t=>/[`'"]movesByKey[`'"]/.test(t)&&/new class/.test(t),'database');
 const [statsName,statsSource]=only(t=>t.includes('shieldMax:0')&&t.includes('megaCrit'),'stats');
 const [abilitiesName]=only(t=>/photosynthesis:\{name:/.test(t),'abilities');
 const newsStrict=[...pool].filter(([,t])=>/version:[`'"]\d+\.\d+\.\d+[`'"],build:/.test(t)&&/notes:/.test(t));
 const [newsName]=newsStrict.length===1?newsStrict[0]:only(t=>/version:[`'"]\d+\.\d+\.\d+[`'"]/.test(t)&&/notes:/.test(t)&&t.length<2e5,'news');
 return{labName,configMap,engineName,engineSource,dbName,statsName,statsSource,abilitiesName,newsName};
}
function extractLocaleRefs(wrapper){
 const langFiles=[...new Set([...wrapper.matchAll(/(?<![\w.-])en-[\w-]+\.js(?![\w.-])/g)].map(m=>m[0]))];
 const langJsonFiles=[...new Set([...wrapper.matchAll(/(?<![\w.-])en-[\w-]+\.json(?![\w.-])/g)].map(m=>m[0]))];
 const i18nMatch=wrapper.match(/(?<![\w.-])i18n-[\w-]+\.js(?![\w.-])/);
 return{langFiles,langJsonFiles,i18nFile:i18nMatch?i18nMatch[0]:null};
}
function extractChunkNames(wrapper,source){
 return[...new Set([...(wrapper+source).matchAll(/(?<![\w.-])[\w.-]+-[\w-]+-[a-z0-9]{6,12}\.js(?![\w.-])/g)].map(m=>m[0].replace(/^\.\//,'')))].filter(n=>!/^(?:main|modulepreload-polyfill|i18n|three|[a-z]{2}|zht)-/.test(n));
}
async function fetchCandidate(output){const {chromium}=require('playwright'),policy=JSON.parse(fs.readFileSync('config/pokebonk-sync.json','utf8')),launch={headless:true};if(process.env.PB_PROXY)launch.proxy={server:process.env.PB_PROXY};if(process.env.PB_CHROME_CHANNEL)launch.channel=process.env.PB_CHROME_CHANNEL;const browser=await chromium.launch(launch);try{const ctx=await browser.newContext({locale:'en-US',serviceWorkers:'block'}),page=await ctx.newPage();await ctx.route('**/*',r=>{const u=new URL(r.request().url());if(u.origin!=='https://pokebonk.com')return r.abort();if(u.pathname==='/'&&r.request().isNavigationRequest())return r.fulfill({contentType:'text/html',body:'<!doctype html><html lang="en"><head><base href="https://pokebonk.com/"></head><body></body></html>'});if(u.pathname.startsWith('/assets/')||u.pathname==='/version.json'||/^\/(?:data|locales)\//.test(u.pathname)||/\/(?:pokemon|moves|learnsets|abilities|types|items|sprites)(?:\.[\w-]+)?\.json$/.test(u.pathname))return r.continue();return r.abort()});
 const get=async u=>{const r=await ctx.request.get(u,{timeout:30000});if(!r.ok())throw Error('Source HTTP '+r.status()+' '+u);const t=await r.text();if(t.length>5e6)throw Error('Oversized source');return t};
 const before=JSON.parse(await get('https://pokebonk.com/version.json')),html=await get('https://pokebonk.com/?lang=en'),entry=html.match(/<script[^>]+src="([^"]*assets\/main-[^"]+)"/);if(!entry)throw Error('Missing source entry');const wrapperURL=new URL(entry[1],'https://pokebonk.com/').href,wrapper=await get(wrapperURL),chunk=wrapper.match(/(?<![\w.-])main-[\w-]+\.js(?![\w.-])/),client=chunk?new URL(chunk[0],wrapperURL).href:wrapperURL,source=await get(client),names=extractChunkNames(wrapper,source),pool=new Map();for(const n of names)pool.set(n,await get(new URL(n,client).href));
 const sel=selectChunks(pool),configURLs=[...sel.configMap.keys()].map(n=>new URL(n,client).href),config=new URL(sel.labName,client).href,engine=new URL(sel.engineName,client).href,dbURL=new URL(sel.dbName,client).href,statsURL=new URL(sel.statsName,client).href,newsURL=new URL(sel.newsName,client).href,abilitiesURL=new URL(sel.abilitiesName,client).href;
 const configSource=[...sel.configMap.entries()].sort((a,b)=>a[0].localeCompare(b[0])).map(([,t])=>t).join('\n');
 if(!/^[a-z0-9]{6,12}$/.test(before.build)||![client,...configURLs,engine,dbURL,statsURL,abilitiesURL,newsURL].every(u=>u.endsWith('-'+before.build+'.js')))throw Error('Mixed source deployment');
 const externalDb=sel.dbName!==sel.engineName;let patched=null,adapterError=null;try{patched=adapt(sel.engineSource,policy.mechanic_fingerprints,policy.primitive_dependencies,[sel.statsSource],{externalDb})}catch(e){adapterError=e.message}
 await page.goto('https://pokebonk.com/?lang=en');if(patched)await page.route('**/assets/sync-inspection.js',r=>r.fulfill({contentType:'application/javascript',body:patched}));
 const {langFiles,langJsonFiles,i18nFile}=extractLocaleRefs(wrapper);if((!langFiles.length&&!langJsonFiles.length)||!i18nFile)throw Error('English locale adapter changed');
 const extracted=await page.evaluate(async({configURLs,newsURL,abilitiesURL,dbURL,externalDb,engine,langs,langJsons,i18n})=>{
  const loc=await import(i18n);if(typeof loc.l!=='function')throw Error('Locale setter changed');
  let dict=null;for(const u of langs){const tr=await import(u);if(tr.default&&typeof tr.default==='object'){dict=tr.default;break}}
  if(!dict){for(const u of langs){const tr=await import(u);if(typeof tr.default==='string'){const r=await fetch(tr.default);if(r.ok){const j=await r.json();if(j&&typeof j==='object'){dict=j;break}}}}}
  if(!dict){for(const u of langJsons){const r=await fetch(u);if(r.ok){const j=await r.json();if(j&&typeof j==='object'){dict=j;break}}}}
  if(!dict)throw Error('English locale adapter changed');
  loc.l('en',dict);
  const mods=await Promise.all([...configURLs,newsURL].map(u=>import(u))),values=mods.flatMap(m=>Object.values(m));
  const pick=(test,label)=>{const xs=values.filter(test);if(xs.length!==1)throw Error('Ambiguous '+label);return xs[0]},league=(()=>{const xs=[...new Map(values.filter(v=>Array.isArray(v)&&v.length>=79&&v[0]?.kit&&v[0]?.challenge).map(v=>[JSON.stringify(v.map(x=>x.id)),v])).values()].sort((a,b)=>b.length-a.length);if(!xs.length)throw Error('Missing League');if(xs.length>1&&xs[1].length===xs[0].length)throw Error('Ambiguous League');return xs[0]})(),lab=pick(v=>Array.isArray(v)&&v[0]?.id==='slot-move','Lab'),items=(()=>{const xs=[...new Map(values.filter(v=>Array.isArray(v)&&v.length>20&&v[0]?.key&&typeof v[0].rarity==='number'&&Array.isArray(v[0].mods)).map(v=>[JSON.stringify(v.map(x=>x.key)),v])).values()].sort((a,b)=>b.length-a.length);if(!xs.length)throw Error('Missing items');if(xs.length>1&&xs[1].length===xs[0].length)throw Error('Ambiguous items');return xs[0]})(),news=pick(v=>Array.isArray(v)&&v[0]?.version&&v[0]?.notes,'news');
  const tr=s=>typeof s==='string'&&dict&&dict[s]?dict[s]:s;
  const result={league,lab:lab.map(x=>({id:x.id,name:tr(x.name),max:x.max,desc:tr(x.desc),costs:Array.from({length:x.max},(_,i)=>x.cost(i))})),items,news:news.slice(0,12).map(x=>{const title=typeof x.title==='function'?x.title():x.title,notes=typeof x.notes==='function'?x.notes():x.notes;return{version:x.version,title:tr(title),notes:Array.isArray(notes)?notes.map(tr):tr(notes)}})};
  if(engine){
   const a=await import('/assets/sync-inspection.js');
   let db=a.sync_db;
   if(externalDb){const dm=await import(dbURL),dbs=Object.values(dm).filter(v=>v&&typeof v==='object'&&v.movesByKey instanceof Map&&typeof v.load==='function');if(dbs.length!==1)throw Error('External database export changed');db=dbs[0];}
   await db.load();result.moves=[...new Set(league.flatMap(x=>x.kit))].map(k=>a.sync_runtime(db.movesByKey.get(k).id));const am=await import(abilitiesURL),passives=Object.values(am).find(v=>v&&typeof v==='object'&&!Array.isArray(v)&&v.photosynthesis);if(!passives)throw Error('Passive table changed');result.passives=passives;result.alpha=a.sync_alpha;result.arches=Object.fromEntries(Object.entries(a.sync_arches).map(([k,v])=>[k,{stats:v.stats}]));result.species=db.all.map(x=>({id:x.id,name:x.name,types:x.types,stats:x.stats}));
  }
  return JSON.parse(JSON.stringify(result))
 },{configURLs,newsURL,abilitiesURL,dbURL,externalDb,engine:!!patched,langs:langFiles.map(f=>new URL(f,client).href),langJsons:langJsonFiles.map(f=>new URL(f,client).href),i18n:new URL(i18nFile,client).href});
 const after=JSON.parse(await get('https://pokebonk.com/version.json'));if(JSON.stringify(before)!==JSON.stringify(after))throw Error('Source deployed during collection; retry next check');const result={schema:1,observed:before,client,config,client_sha256:hash(source),config_sha256:hash(configSource),adapter_ok:!!patched,adapter_error:adapterError,...extracted};fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify({observed:before,adapter_ok:result.adapter_ok,lab:result.lab.length,items:result.items.length,moves:result.moves?.length||0}));}finally{await browser.close()}}
module.exports={fingerprint,inspect,baseline,adapt,primitives,valuesPresent,selectChunks,extractLocaleRefs,extractChunkNames};if(require.main===module)fetchCandidate(process.argv[2]||'candidate.json').catch(e=>{console.error(e.message);process.exit(1)});

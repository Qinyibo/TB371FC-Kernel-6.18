const fs=require("fs"), vm=require("vm"), assert=require('assert');
const html=fs.readFileSync("../outputs/TB371FC-W02-open.html","utf8");
const md=fs.readFileSync("../outputs/TB371FC-W02-open.md","utf8");
const sections=Array.from(html.matchAll(/<section data-state="([^"]+)">([\s\S]*?)<\/section>/g),m=>{const rows=Array.from(m[2].matchAll(/<tr>(.*?)<\/tr>/g),x=>({textContent:x[1].replace(/<[^>]*>/g,'')}));return {dataset:{state:m[1]},querySelectorAll:()=>rows,querySelector:()=>({})}});
const items=sections.flatMap(s=>s.querySelectorAll());
const q1=JSON.parse(fs.readFileSync("<PROJECT_ROOT>/queue.json","utf8").replace(/^\uFEFF/,''));
assert.equal(items.length,44);assert.equal(new Set(items.map(r=>r.textContent.match(/^#([0-9]+[A-Z]?|HALL|APEX)/)[1])).size,44);
for(const q of q1.filter(q=>q.state!=="done")){assert(md.includes('| '+q.id+' | '+q.title+' | '));assert.equal(sections.find(s=>s.dataset.state===q.state).querySelectorAll().filter(r=>r.textContent.startsWith('#'+q.id+q.title)).length,1)}
const buttons=Array.from(html.matchAll(/<button data-filter="([^"]+)"/g),m=>({dataset:{filter:m[1]},setAttribute(k,v){this[k]=v}}));
const bar={value:''},count={};const document={querySelector:()=>bar,querySelectorAll:k=>k==='button'?buttons:sections,getElementById:()=>count};
vm.runInNewContext(html.match(/<script>([\s\S]+?)<\/script>/)[1],{document},{timeout:500});
for (const [i,n]of [44,2,19,16,7].entries()){buttons[i].onclick();assert.equal(items.filter(r=>!r.hidden).length,n)}
buttons[0].onclick();for(const [q,n] of [['#08d',1],['#47',1],['nomatch12345',0],['',44]]){bar.value=q;bar.oninput();assert.equal(items.filter(r=>!r.hidden).length,n)}
console.log('PASS 44 current open IDs, titles and states in HTML + Markdown, five filters, live search, empty and reset.')

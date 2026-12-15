// node build.js  -> out/handbook.html (relative img), out/handbook_single.html (all inlined)
const fs=require('fs'), path=require('path');
const katex=require('katex');
const md=require('markdown-it')({html:true,typographer:false})
  .use(require('markdown-it-texmath'),{engine:katex,delimiters:'dollars',katexOptions:{throwOnError:true,strict:false}})
  .use(require('markdown-it-anchor').default||require('markdown-it-anchor'),{slugify:s=>s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'')});
const ROOT=path.resolve(__dirname,'..');
const files=fs.readdirSync(path.join(ROOT,'src')).filter(f=>f.endsWith('.md')).sort();
let body='', toc=[];
for(const f of files){
  const src=fs.readFileSync(path.join(ROOT,'src',f),'utf8');
  const env={}; const toks=md.parse(src,env);
  for(let i=0;i<toks.length;i++){ if(toks[i].type==='heading_open' && (toks[i].tag==='h1'||toks[i].tag==='h2')){
      toc.push({lvl:toks[i].tag, id:toks[i].attrGet('id'), text:toks[i+1].content.replace(/\$[^$]*\$/g,'')}); } }
  body+=`<section class="chap">${md.renderer.render(toks,md.options,env)}</section>\n`;
}
const tocHtml='<nav class="toc"><h1>Obsah</h1><ul>'+toc.map(t=>`<li class="${t.lvl}"><a href="#${t.id}">${t.text}</a></li>`).join('')+'</ul></nav>';
let kcss=fs.readFileSync(path.join(__dirname,'node_modules/katex/dist/katex.min.css'),'utf8');
const css=fs.readFileSync(path.join(__dirname,'style.css'),'utf8');
const title=fs.readFileSync(path.join(ROOT,'src','title.html'),'utf8');
function page(kc,b){return `<!DOCTYPE html><html lang="cs"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LCs_analysis – Příručka (Handbook)</title><style>${kc}</style><style>${css}</style></head><body>${title}${tocHtml}${b}</body></html>`;}
// relative version: fonts from katex dir copied to out/fonts
fs.mkdirSync(path.join(ROOT,'out','fonts'),{recursive:true});
for(const f of fs.readdirSync(path.join(__dirname,'node_modules/katex/dist/fonts'))) fs.copyFileSync(path.join(__dirname,'node_modules/katex/dist/fonts',f),path.join(ROOT,'out','fonts',f));
fs.writeFileSync(path.join(ROOT,'out','handbook.html'),page(kcss,body.replace(/src="img\//g,'src="../img/')));
// single: woff2 fonts + images inlined
let kc2=kcss.replace(/url\(fonts\/([^)]+\.woff2)\)/g,(m,f)=>`url(data:font/woff2;base64,${fs.readFileSync(path.join(__dirname,'node_modules/katex/dist/fonts',f)).toString('base64')})`).replace(/,url\(fonts\/[^)]+\.(woff|ttf)\) format\("(woff|truetype)"\)/g,'');
let b2=body.replace(/src="img\/([^"]+)"/g,(m,f)=>`src="data:image/${f.endsWith('.png')?'png':'jpeg'};base64,${fs.readFileSync(path.join(ROOT,'img',f)).toString('base64')}"`);
fs.writeFileSync(path.join(ROOT,'out','handbook_single.html'),page(kc2,b2));
console.log('ok', files.length,'chapters', toc.length,'toc');

import re, subprocess

OBF='/workspace/_fusion/node_modules/.bin/javascript-obfuscator'
OPTS=['--compact','true','--control-flow-flattening','true','--control-flow-flattening-threshold','0.9',
 '--string-array','true','--string-array-threshold','1','--string-array-encoding','rc4',
 '--string-array-wrappers-count','5','--string-array-wrappers-type','function','--self-defending','true',
 '--debug-protection','true','--identifier-names-generator','hexadecimal','--unicode-escape-sequence','true',
 '--numbers-to-expressions','true','--split-strings','true','--split-strings-chunk-length','8',
 '--dead-code-injection','true','--dead-code-injection-threshold','0.4']

def obf_js(js):
    open('_tmp.js','w',encoding='utf-8').write(js)
    r=subprocess.run([OBF,'_tmp.js','--output','_tmp.obf.js']+OPTS,capture_output=True,text=True)
    if r.returncode!=0: raise RuntimeError(r.stderr[:500])
    return open('_tmp.obf.js',encoding='utf-8').read()

def assemble(html, js):
    return re.sub(r'<script>[\s\S]*?</script>', lambda m:'<script>\n'+js+'\n</script>', html, count=1)

# ---- FR: normalizar base.html -> fr_base.html (placeholder + expStr/expFooter dinámicos)
s=open('fr_src.html',encoding='utf-8').read()
s=s.replace('const E="2027-01-07T18:30:00Z",D=new Date(E),now=new Date(),days=Math.max(0,Math.ceil((D-now)/864e5)),L={',
 'const E="FR_EXPIRY_ISO",D=new Date(E),now=new Date(),days=Math.max(0,Math.ceil((D-now)/864e5)),expStr=D.toLocaleDateString("fr-FR",{day:"2-digit",month:"2-digit",year:"numeric"}),L={')
s=s.replace('"Version d\'évaluation · expire le 7 janvier 2027"','"Version d\'évaluation · expire le "+expStr')
s=s.replace('"Versión de evaluación · vence el 7 de enero de 2027"','"Versión de evaluación · vence el "+expStr')
s=s.replace('"Evaluation version · expires 7 January 2027"','"Evaluation version · expires "+expStr')
s=s.replace("trialText:\"Version d'évaluation · expire le \"+expStr,","trialText:\"Version d'évaluation · expire le \"+expStr,expFooter:\"Expiration : \"+expStr,")
s=s.replace('trialText:"Versión de evaluación · vence el "+expStr,','trialText:"Versión de evaluación · vence el "+expStr,expFooter:"Vence: "+expStr,')
s=s.replace('trialText:"Evaluation version · expires "+expStr,','trialText:"Evaluation version · expires "+expStr,expFooter:"Expires: "+expStr,')
open('fr_base.html','w',encoding='utf-8').write(s)
assert 'FR_EXPIRY_ISO' in s and s.count('expFooter')==3+1  # 3 en JS + 1 en HTML
print('fr_base normalizado OK')

# ---- FR master (sin caducidad)
m=s
m=m.replace('const E="FR_EXPIRY_ISO",D=new Date(E),now=new Date(),days=Math.max(0,Math.ceil((D-now)/864e5)),expStr=D.toLocaleDateString("fr-FR",{day:"2-digit",month:"2-digit",year:"numeric"}),L={','const L={')
m=m.replace("trialText:\"Version d'évaluation · expire le \"+expStr,expFooter:\"Expiration : \"+expStr,","trialText:\"Version d'évaluation · copie maestra VTS · sans expiration\",")
m=m.replace('trialText:"Versión de evaluación · vence el "+expStr,expFooter:"Vence: "+expStr,','trialText:"Versión de evaluación · copia maestra VTS · sin caducidad",')
m=m.replace('trialText:"Evaluation version · expires "+expStr,expFooter:"Expires: "+expStr,','trialText:"Evaluation version · VTS master copy · no expiry",')
m=m.replace('trialCount:days+" jours restants au maximum",','trialCount:"Sans expiration",')
m=m.replace('trialCount:days+" días restantes como máximo",','trialCount:"Sin caducidad",')
m=m.replace('trialCount:days+" days remaining at most",','trialCount:"No expiry",')
m=m.replace('expFooter:"Expiration : "+expStr,','').replace('expFooter:"Vence: "+expStr,','').replace('expFooter:"Expires: "+expStr,','')
m=re.sub(r'if\(now>D\)\{[^{}]*\}\s*else\{[^{}]*\}','',m)
m=m.replace('<span id="expFooter">Expiration : 07/01/2027</span>','<span id="expFooter">Copie maîtresse · sans expiration</span>')
js=obf_js(re.search(r'<script>([\s\S]*?)</script>',m).group(1))
open('fr/index.html','w',encoding='utf-8').write(assemble(m,js)) if __import__('os').makedirs('fr',exist_ok=True) is None else None
open('fr/index.html','w',encoding='utf-8').write(assemble(m,js))
print('fr master OK')

# ---- PH master
p=open('ph_base.html',encoding='utf-8').read()
pm=p
pm=pm.replace('const E="PH_EXPIRY_ISO",D=new Date(E),now=new Date(),days=Math.max(0,Math.ceil((D-now)/864e5)),expStr=D.toLocaleDateString("en-PH",{day:"numeric",month:"long",year:"numeric"}),L={','const L={')
pm=pm.replace('trialText:"Evaluation copy · expires "+expStr,','trialText:"Evaluation copy · VTS master copy · no expiry",')
pm=pm.replace('trialCount:days+" days remaining at most",','trialCount:"No expiry",')
pm=pm.replace('expFooter:"Expires: "+expStr,','')
pm=re.sub(r'if\(now>D\)\{[^{}]*\}\s*else\{[^{}]*\}','',pm)
pm=pm.replace('<span id="expFooter">Expiry: set when delivered</span>','<span id="expFooter">Master copy · no expiry</span>')
js2=obf_js(re.search(r'<script>([\s\S]*?)</script>',pm).group(1))
__import__('os').makedirs('ph',exist_ok=True)
open('ph/index.html','w',encoding='utf-8').write(assemble(pm,js2))
print('ph master OK')

# ---- generador de envíos (copia por usuario, caducidad = envío + 30 días)
gen='''#!/usr/bin/env python3
# Genera la copia de envío para un usuario: caducidad = fecha de envío + 30 días.
# Uso: python3 build_envio.py fr|ph "YYYY-MM-DDTHH:MM:SSZ" salida.html
import re, subprocess, sys
OBF='/workspace/_fusion/node_modules/.bin/javascript-obfuscator'
OPTS=['--compact','true','--control-flow-flattening','true','--control-flow-flattening-threshold','0.9',
 '--string-array','true','--string-array-threshold','1','--string-array-encoding','rc4',
 '--string-array-wrappers-count','5','--string-array-wrappers-type','function','--self-defending','true',
 '--debug-protection','true','--identifier-names-generator','hexadecimal','--unicode-escape-sequence','true',
 '--numbers-to-expressions','true','--split-strings','true','--split-strings-chunk-length','8',
 '--dead-code-injection','true','--dead-code-injection-threshold','0.4']
lang,iso,out=sys.argv[1],sys.argv[2],sys.argv[3]
src=open('fr_base.html' if lang=='fr' else 'ph_base.html',encoding='utf-8').read()
src=src.replace('FR_EXPIRY_ISO' if lang=='fr' else 'PH_EXPIRY_ISO',iso)
js=re.search(r'<script>([\\s\\S]*?)</script>',src).group(1)
open('_e.js','w',encoding='utf-8').write(js)
r=subprocess.run([OBF,'_e.js','--output','_e.obf.js']+OPTS,capture_output=True,text=True)
if r.returncode!=0: raise RuntimeError(r.stderr[:500])
obf=open('_e.obf.js',encoding='utf-8').read()
open(out,'w',encoding='utf-8').write(re.sub(r'<script>[\\s\\S]*?</script>',lambda m:'<script>\\n'+obf+'\\n</script>',src,count=1))
print('envío generado:',out,'caduca',iso)
'''
open('build_envio.py','w',encoding='utf-8').write(gen)
print('build_envio.py listo')

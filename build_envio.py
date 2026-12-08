#!/usr/bin/env python3
# Genera la copia de envío para un usuario. Uso: python3 build_envio.py fr|ph "ISO del envío" salida.html
# Caducidad = momento de envío + 30 días (menos 5 minutos para que el contador marque 30 al abrir).
import re, subprocess, sys
from datetime import datetime, timedelta, timezone
OBF='/workspace/_fusion/node_modules/.bin/javascript-obfuscator'
OPTS=['--compact','true','--control-flow-flattening','true','--control-flow-flattening-threshold','0.9',
 '--string-array','true','--string-array-threshold','1','--string-array-encoding','rc4',
 '--string-array-wrappers-count','5','--string-array-wrappers-type','function','--self-defending','true',
 '--debug-protection','true','--identifier-names-generator','hexadecimal','--unicode-escape-sequence','true',
 '--numbers-to-expressions','true','--split-strings','true','--split-strings-chunk-length','8',
 '--dead-code-injection','true','--dead-code-injection-threshold','0.4']
lang,send_iso,out=sys.argv[1],sys.argv[2],sys.argv[3]
send=datetime.fromisoformat(send_iso.replace('Z','+00:00'))
exp=send+timedelta(days=30)-timedelta(minutes=5)
iso=exp.strftime('%Y-%m-%dT%H:%M:%SZ')
src=open('fr_base.html' if lang=='fr' else 'ph_base.html',encoding='utf-8').read()
src=src.replace('FR_EXPIRY_ISO' if lang=='fr' else 'PH_EXPIRY_ISO',iso)
js=re.search(r'<script>([\s\S]*?)</script>',src).group(1)
open('_e.js','w',encoding='utf-8').write(js)
r=subprocess.run([OBF,'_e.js','--output','_e.obf.js']+OPTS,capture_output=True,text=True)
if r.returncode!=0: raise RuntimeError(r.stderr[:500])
obf=open('_e.obf.js',encoding='utf-8').read()
open(out,'w',encoding='utf-8').write(re.sub(r'<script>[\s\S]*?</script>',lambda m:'<script>\n'+obf+'\n</script>',src,count=1))
print('envío generado:',out,'| enviado',send_iso,'| caduca',iso)

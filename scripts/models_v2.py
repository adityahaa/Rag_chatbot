from pathlib import Path
import requests,sys,hashlib
root=Path(__file__).resolve().parents[1]/'models'
for name,repo,rev in [('ranker','cross-encoder/ms-marco-TinyBERT-L-2-v2','81d1926f67cb8eee2c2be17ca9f793c7c3bd20cc'),('qwen','Qwen/Qwen2.5-0.5B-Instruct','7ae557604adf67be50417f59c2c2f167def9a775')]:
    if name=='qwen' and '--generator' not in sys.argv: continue
    dest=root/name
    dest.mkdir(exist_ok=True)
    for f in ['config.json','tokenizer.json','tokenizer_config.json','model.safetensors']:
        p=dest/f
        if p.exists(): continue
        tmp=p.with_suffix('.part')
        with requests.get(f'https://huggingface.co/{repo}/resolve/{rev}/{f}',stream=True,timeout=90) as r:
            r.raise_for_status()
            with tmp.open('wb') as out:
                for block in r.iter_content(1024**2): out.write(block)
        tmp.replace(p)
        print(name,f,p.stat().st_size,flush=True)

import argparse, json, random, re
from collections import Counter
from pathlib import Path
from time import perf_counter

HOME=Path(__file__).resolve().parent
CORPUS = (
"请查看下载窗口，下载结束再告诉我", "下载结束后不要关掉窗口", "把冰核点亮，等天黑再查看灯塔",
"状态正常就不用通知我", "请看右边那个窗口", "你好，欢迎测试 Au", "给灯塔增加两点亮度",
"please check the download window", "notify me when the download is complete",
"do not close the window before the download finishes", "show me the status of the right window",
"please inspect the beacon", "wait until dark before turning on the ice core",
"帮我 check 一下 download 窗口", "等 download 完成再 notify 我", "Au tokenizer 中英一起分",
"别把 beacon 关了，keep it on", "请查看 status，不要 close 窗口", "我想 inspect 冰核",
"把 Glimmer 的 download 进度给我", "notify 我 when the download finishes", "先看右边的 window",
"请打开 settings，检查 status", "打开 settings 里的 download 选项", "把 input 切到 English",
"don't close 窗口，keep it open", "download完成后提醒我", "先 inspect beacon 再动冰核",
"右边的 window 状态怎么样", "show the Glimmer download progress", "close only after the download completes",
)
TEST = [
 ("zh","帮我查看右边的下载窗口，结束后再通知我"),
 ("zh","请不要关闭灯塔，等天黑再查看冰核"),
 ("en","please check the beacon and notify me when it gets dark"),
 ("en","show me the download progress before closing the right window"),
 ("mixed","先 inspect 冰核，别 close 右边的 window"),
 ("mixed","等 Glimmer 下载完再 notify 我，don't close 窗口"),
 ("mixed","请查看 settings 里的 download 状态"),
 ("mixed","please检查右边window，完成后再提醒我"),
 ("raw","   猫咪\t🐈‍⬛\r\n「𠮷」 é e\u0301\x00  "),
 ("raw",""),
]

# Au VM: general-purpose integer/vector/map primitives only.
ARITY = dict(set=2, add=3, lt=3, len=2, get=3, pair=3, find=4,
             put=4, brz=2, jump=1, ret=1)
REG = re.compile(r"%[a-zA-Z][a-zA-Z0-9_]*\Z")
LABEL = re.compile(r"[a-zA-Z][a-zA-Z0-9_]*\Z")
def compile_au(source):
    code=[]; labels={}
    for n,line in enumerate(source.splitlines(),1):
        s=line.split(";",1)[0].strip()
        if not s: continue
        if s.endswith(":"):
            label=s[:-1]
            if not LABEL.fullmatch(label) or label in labels: raise ValueError(f"bad label line {n}")
            labels[label]=len(code)
            continue
        op,*args=s.split()
        if op not in ARITY or len(args)!=ARITY[op]: raise ValueError(f"bad instruction line {n}")
        if op not in {"put","brz","jump","ret"} and not REG.fullmatch(args[0]):
            raise ValueError(f"expected output register line {n}")
        code.append((op,args))
    for op,args in code:
        if op in {"brz","jump"} and (args[-1] not in labels or labels[args[-1]]==len(code)):
            raise ValueError("branch target is not an instruction")
    return code,labels

def execute(compiled, registers, fuel=4000000):
    code,labels=compiled
    r=dict(registers)
    pc=0
    def v(x):
        return r[x] if x.startswith("%") else int(x)
    for _ in range(fuel):
        if not 0<=pc<len(code): raise ValueError("Au program fell off the end")
        op,a=code[pc]
        pc+=1
        d=a[0]
        if op=="set": r[d]=v(a[1])
        elif op=="add": r[d]=v(a[1])+v(a[2])
        elif op=="lt": r[d]=int(v(a[1])<v(a[2]))
        elif op=="len": r[d]=len(v(a[1]))
        elif op=="get": r[d]=v(a[1])[v(a[2])]
        elif op=="pair": r[d]=(v(a[1]),v(a[2]))
        elif op=="find": r[d]=v(a[1]).get(v(a[2]),v(a[3]))
        elif op=="put":
            i,n,item=map(v,a[1:])
            if not 0<=i<=len(r[d]) or not 0<=n<=len(r[d])-i: raise ValueError("invalid slice")
            r[d][i:i+n]=[item]
        elif op=="brz":
            if not v(d): pc=labels[a[1]]
        elif op=="jump": pc=labels[d]
        elif op=="ret": return v(d)
    raise ValueError("Au instruction budget exceeded")

def merge_all(tokens,pair,new):
    out=[]; j=0
    while j<len(tokens):
        if j+1<len(tokens) and (tokens[j],tokens[j+1])==pair:
            out.append(new); j+=2
        else:
            out.append(tokens[j]); j+=1
    return out

def train(lines,merges=384):
    corpus=[list(s.encode()) for s in lines]; table=[]
    for _ in range(merges):
        freq=Counter(p for s in corpus for p in zip(s,s[1:]))
        if not freq: break
        pair=min(freq,key=lambda p:(-freq[p],p))
        if freq[pair]<2: break
        corpus=[merge_all(x,pair,256+len(table)) for x in corpus]
        table.append(pair)
    return table

class Tokenizer:
    def __init__(self,table):
        self.table=table
        self.m={tuple(p):i for i,p in enumerate(table,256)}
        self.pieces=[bytes([i]) for i in range(256)]
        for a,b in table: self.pieces.append(self.pieces[a]+self.pieces[b])
        self.code=compile_au((HOME/"tokenizer.au").read_text(encoding="utf-8-sig"))
    def encode(self,s):
        data=s.encode("utf-8")
        if len(data)>512: raise ValueError("prototype limit: 512 UTF-8 bytes per call")
        return execute(self.code,{"%t":list(data),"%m":self.m,"%limit":len(self.pieces)})
    def decode(self,ids):
        if any(not isinstance(i,int) or not 0<=i<len(self.pieces) for i in ids): raise ValueError("token id is out of range")
        return b"".join(self.pieces[i] for i in ids).decode("utf-8")
    def reference(self,s):
        # Used only by tests, never by encode: apply each learned rule in order.
        ids=list(s.encode())
        for i,p in enumerate(self.table,256): ids=merge_all(ids,tuple(p),i)
        return ids

def checks(t):
    assert not set(CORPUS)&{s for _,s in TEST}
    rows=[]
    for group,s in TEST:
        ids=t.encode(s)
        assert t.decode(ids)==s and ids==t.reference(s)
        rows.append(dict(group=group,text=s,utf8_bytes=len(s.encode()),unicode_chars=len(s),ids=ids,
                         pieces=[t.pieces[i].decode(errors="backslashreplace") for i in ids]))
    rng=random.Random(20261220)
    bits=["a","AA"," window","设置","灯塔","download","请","嗯","🫂","𠮷","é","e\u0301","\t","\r\n","\x00"]
    for _ in range(100):
        s="".join(rng.choices(bits,k=rng.randrange(30)))
        ids=t.encode(s)
        assert t.decode(ids)==s and ids==t.reference(s)
    # Check crosses a script boundary in one symbol, not just a shared vocabulary.
    mixed=[r for r in rows if r["group"]=="mixed"]
    cross=sum(bool(re.search(r"[A-Za-z]",p) and re.search(r"[\u3400-\u9fff]",p)) for r in mixed for p in r["pieces"])
    t0=perf_counter()
    for _ in range(40):
        for row in mixed: t.encode(row["text"])
    return {"vocab_size":len(t.pieces),"training_lines":len(CORPUS),"roundtrip_and_reference_passes":110,
            "mixed_tokens":sum(len(r["ids"]) for r in mixed),"mixed_bytes":sum(r["utf8_bytes"] for r in mixed),
            "mixed_chars":sum(r["unicode_chars"] for r in mixed),"mixed_cross_script_pieces":cross,
            "cpu_ms_per_mixed_line":1000*(perf_counter()-t0)/(40*len(mixed)),"examples":rows}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--train",action="store_true")
    ap.add_argument("--test",action="store_true")
    ap.add_argument("text",nargs="?")
    a=ap.parse_args()
    path=HOME/"vocab.json"
    if a.train:
        table=train(CORPUS)
        path.write_text(json.dumps(table,separators=(",",":")),encoding="utf-8")
    else: table=json.loads(path.read_text(encoding="utf-8"))
    t=Tokenizer(table)
    if a.test:
        results=checks(t)
        (HOME/"benchmark.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
        print(json.dumps({k:v for k,v in results.items() if k!="examples"}))
    if a.text is not None:
        ids=t.encode(a.text)
        print(json.dumps({"ids":ids,"roundtrip":t.decode(ids)},ensure_ascii=False))

if __name__=="__main__": main()


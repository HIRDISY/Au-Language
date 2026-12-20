"""Au Tools v0: split, validate/compare, and read back S1/M2 numeric IR."""
import argparse, json, re, unicodedata

class Unclear(ValueError): pass
OP=("点亮","熄灭","查看")
OBJ=("冰核","灯塔")
OPS={"点亮":0,"打开":0,"light up":0,"turn on":0,"熄灭":1,"关掉":1,
     "turn off":1,"switch off":1,"close":1,"查看":2,"检查":2,"inspect":2,"check":2}
OBJECTS={"冰核":0,"ice core":0,"灯塔":1,"beacon":1,"它":2,"it":2,"另一个":3,"the other one":3}
CONDS={"天黑":[1],"起风":[2],"dark":[1],"windy":[2],"it is dark":[1],"it is windy":[2]}
QUOTES={'"':'"',"'":"'","“":"”","‘":"’","「":"」","『":"』","《":"》"}
def apostrophe(s,i):
    return s[i] in "'’" and 0<i<len(s)-1 and s[i-1].isascii() and s[i-1].isalnum() and s[i+1].isascii() and s[i+1].isalnum()
def split(source):
    if not isinstance(source,str) or not 0<len(source)<=2048:raise Unclear("需要 1 到 2048 字符")
    out=[];stack=[];i=0;start=0
    def cut(j):
        x=source[start:j].strip().strip("，,").strip()
        if x:out.append(x)
    while i<len(source):
        c=source[i]
        if stack:
            if c=="\\" and stack[-1] in ('"',"'"): i+=2;continue
            if c==stack[-1] and not apostrophe(source,i):stack.pop()
            elif c in "“‘「『《" and c in QUOTES:stack.append(QUOTES[c])
            i+=1;continue
        if c in QUOTES and not apostrophe(source,i):
            stack.append(QUOTES[c]);i+=1;continue
        if c in ";；\n。":
            cut(i);i+=1;start=i;continue
        if c in ",，":
            rest=source[i+1:]
            m=re.match(r"\s*(?:然后|接着|再(?=查看|点亮|熄灭|不要|关掉|等到)|then\b|and then\b)\s*",rest,re.I)
            prefix=source[start:i].lstrip().lower()
            if m and not re.match(r"^(?:如果|除非|若|if\b|unless\b)",prefix):
                cut(i);i+=1+m.end();start=i;continue
        i+=1
    if stack:raise Unclear("引号没闭合")
    cut(len(source))
    if not 1<=len(out)<=32:raise Unclear("没有可解析的步骤，或超过 32 步")
    return out

def alt(v):return "|".join(re.escape(x) for x in sorted(v,key=len,reverse=True))
ACT=re.compile(r"(?:先\s*|请\s*|first\s+|please\s+)?(?:(不要|别|不许|do not|don't|never)\s*)?("+alt(OPS)+r")\s*(?:the\s+|那个\s*)?("+alt(OBJECTS)+r")")
BRANCH=(
 (r"(?:如果|若)\s*(.+?)\s*(?:,\s*就?|就)\s*(.+)",False),
 (r"除非\s*(.+?)\s*,?\s*否则\s*(.+)",True),
 (r"if\s+(.+?)\s*,\s*(.+)",False),
 (r"unless\s+(.+?)\s*,\s*(.+)",True),
)
def norm(s):return " ".join(unicodedata.normalize("NFKC",s).casefold().replace("’","'").split()).rstrip("。.!！")
def condition(s,depth=0):
    if depth>8:raise Unclear("条件太深")
    s=s.strip()
    if s in CONDS:return CONDS[s][:]
    for op,sep in ((5,r"或者|或|\bor\b"),(4,r"并且|且|\band\b")):
        parts=re.split(sep,s,maxsplit=1)
        if len(parts)==2:return [op,*(condition(x,depth+1) for x in parts)]
    for p in ("还没","没有","没","not "):
        if s.startswith(p):return [3,condition(s[len(p):],depth+1)]
    raise Unclear(f"无法确认条件：{s}")
def action(s,last=None):
    m=ACT.fullmatch(s.strip())
    if not m:raise Unclear(f"无法确认动作：{s}")
    neg,o,t=m.groups()
    b=OBJECTS[t]
    if b>=2:
        if last is None:raise Unclear(f"无法确认「{t}」指谁")
        b=last if b==2 else 1-last
    return [1,OPS[o],b,int(neg is not None)]
def reference(clauses):
    out=[];last=None
    for raw in clauses:
        # Quoted text is preserved by split, never interpreted as an action by this grammar.
        if any(c in QUOTES and not apostrophe(raw,i) for i,c in enumerate(raw)):
            raise Unclear("当前无法核对含引用文字的动作，不把引用当成指令")
        s=norm(raw)
        branch=next(((m,neg) for pat,neg in BRANCH if (m:=re.fullmatch(pat,s))),None)
        if branch:
            m,negative=branch
            c,b=m.groups()
            bs=re.split(r"\s*,\s*(?:否则\s*|otherwise\s+)",b)
            if len(bs)>2:raise Unclear("分支范围不明确")
            expr=condition(c)
            out.append([3,[3,expr] if negative else expr,[action(bs[0])],
                         [action(bs[1])] if len(bs)==2 else []])
            last=None;continue
        wa=re.fullmatch(r"等\s*(.+?)\s*再\s*(.+)|wait until\s+(.+?)\s*,\s*then\s+(.+)",s)
        if wa:
            a,b,c,d=wa.groups()
            row=action(b or d,last)
            out.extend(([2,condition(a or c)],row));last=row[2];continue
        bare=re.fullmatch(r"(?:等到\s*|wait until\s+)(.+)",s)
        if bare:
            out.append([2,condition(bare[1])]);continue
        row=action(s,last);out.append(row);last=row[2]
    return out
def validate(p):
    budget=256
    def spend(depth):
        nonlocal budget
        budget-=1
        if depth>16 or budget<0:raise Unclear("Au 程序超过结构上限")
    def enum(v,allowed):
        if type(v) is not int or v not in allowed:raise Unclear("Au 字段不合法")
    def expr(x,d):
        spend(d)
        if not isinstance(x,list) or not x:raise Unclear("Au 缺少条件")
        o=x[0];enum(o,range(1,6))
        if len(x)!=(1 if o<3 else 2 if o==3 else 3):raise Unclear("Au 条件字段数不对")
        for e in x[1:]:expr(e,d+1)
    def seq(rows,d,empty=False):
        if not isinstance(rows,list) or (not rows and not empty):raise Unclear("Au 缺少步骤")
        for r in rows:
            spend(d)
            if not isinstance(r,list) or not r:raise Unclear("Au 步骤格式不对")
            o=r[0];enum(o,(1,2,3))
            if len(r)!=(2 if o==2 else 4):raise Unclear("Au 步骤字段数不对")
            if o==1:
                enum(r[1],range(3));enum(r[2],range(2));enum(r[3],range(2))
            elif o==2:expr(r[1],d+1)
            else:expr(r[1],d+1);seq(r[2],d+1,True);seq(r[3],d+1,True)
    seq(p,0);return p
def explain(p):
    validate(p)
    def say(c):
        o=c[0]
        if o<3:return ("天黑","起风")[o-1]
        if o==3:return "不满足（"+say(c[1])+"）"
        return "（"+say(c[1])+(" 且 " if o==4 else " 或 ")+say(c[2])+"）"
    lines=[]
    def seq(rows,pad=""):
        for r in rows:
            if r[0]==1:lines.append(pad+("禁止" if r[3] else "")+OP[r[1]]+OBJ[r[2]])
            elif r[0]==2:lines.append(pad+"等待："+say(r[1]))
            else:
                lines.append(pad+"如果 "+say(r[1])+"：");seq(r[2],pad+"  ")
                if r[3]:lines.append(pad+"否则：");seq(r[3],pad+"  ")
    seq(p)
    return lines
def inspect(text,candidate=None):
    """Never execute. Candidate supplied -> must exactly match independent known reading."""
    out={}
    try:
        out["clauses"]=split(text)
        if candidate is not None:out["candidate_readback"]=explain(candidate)
        expected=validate(reference(out["clauses"]))
        out["readback"]=explain(expected)
        if candidate is not None and candidate!=expected:
            return dict(out,status="meaning_mismatch",au=None)
        return dict(out,status="matches_reference" if candidate is not None else "parsed_by_rules",au=expected)
    except (Unclear,RecursionError) as e:
        return dict(out,status="needs_review",reason=str(e),au=None)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("text");ap.add_argument("--candidate",help="path to candidate Au JSON")
    a=ap.parse_args()
    cand=None
    if a.candidate:
        try:
            with open(a.candidate,encoding="utf-8-sig") as f: cand=json.load(f)
            if cand is None:raise ValueError("文件中没有候选程序")
        except (OSError,ValueError,RecursionError) as e:
            print(json.dumps({"status":"needs_review","reason":str(e),"au":None},ensure_ascii=False));return
    print(json.dumps(inspect(a.text,cand),ensure_ascii=False,indent=2))
if __name__=="__main__":main()


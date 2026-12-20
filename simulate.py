import argparse
import json
from pathlib import Path
from au_tools import validate

def condition(expr,state):
    op=expr[0]
    if op<=2:return op in state
    if op==3:return not condition(expr[1],state)
    if op==4:return condition(expr[1],state) and condition(expr[2],state)
    return condition(expr[1],state) or condition(expr[2],state)

class World:
    def __init__(self,program):
        self.todo=list(validate(program))
        self.lights=[False,True]
        self.trace=[]
    def tick(self,*facts):
        state=set(facts)
        while self.todo:
            row=self.todo[0]
            op=row[0]
            if op==2 and not condition(row[1],state):return "waiting"
            self.todo.pop(0)
            if op==1:
                _,act,entity,forbid=row
                if forbid:self.trace.append(["prohibited",act,entity])
                elif act==2:self.trace.append(["read",entity,self.lights[entity]])
                else:
                    self.lights[entity]=act==0
                    self.trace.append(["set",entity,self.lights[entity]])
            if op==3:self.todo[:0]=row[2] if condition(row[1],state) else row[3]
        return "done"

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("program",type=Path)
    p=cli.parse_args()
    w=World(json.loads(p.program.read_text(encoding="utf-8-sig")))
    print(json.dumps({"ticks":[w.tick(),w.tick(1,2)],"trace":w.trace}))


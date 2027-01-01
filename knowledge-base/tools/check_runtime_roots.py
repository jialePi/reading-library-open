"""Independent stack VM, precise nonmoving GC, and two-register spill model."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Ref:
    oid:int
class Heap:
    def __init__(self): self.objects={}; self.next=0
    def alloc(self,edges=()):
        r=Ref(self.next); self.next+=1; self.objects[r.oid]=list(edges); return r
    def collect(self,roots):
        marked=set();todo=list(roots)
        while todo:
            r=todo.pop()
            if not isinstance(r,Ref): continue
            assert r.oid in self.objects,'dangling root/edge'
            if r.oid in marked: continue
            marked.add(r.oid);todo.extend(self.objects[r.oid])
        dead=set(self.objects)-marked
        for oid in dead: del self.objects[oid]
        return dead

def vm(functions):
    stack=[];frames=[['main',0,0]];maximum=1
    while frames:
        frame=frames[-1];name,pc,base=frame
        ins=functions[name][pc];frame[1]+=1;op,*a=ins
        if op=='const':stack.append(a[0])
        elif op=='local':stack.append(stack[base+a[0]])
        elif op=='add':
            right=stack.pop();left=stack.pop();stack.append(left+right)
        elif op=='call':
            fn,arity=a;frames.append([fn,0,len(stack)-arity]);maximum=max(maximum,len(frames))
        elif op=='ret':
            result=stack.pop();del stack[base:];frames.pop();stack.append(result)
        else:raise ValueError(op)
    assert len(stack)==1
    return stack[0],maximum

def main():
    f={'main':[('const',10),('const',3),('call','twice',1),('add',),('ret',)],
       'twice':[('local',0),('call','inc',1),('call','inc',1),('ret',)],
       'inc':[('local',0),('const',1),('add',),('ret',)]}
    assert vm(f)==(15,3) # caller temporary 10 survives both nested calls
    h=Heap();data=h.alloc();up=h.alloc([data]);closure=h.alloc([up])
    a=h.alloc();b=h.alloc([a]);h.objects[a.oid]=[b]
    assert h.collect([closure,123])=={a.oid,b.oid}
    assert set(h.objects)=={data.oid,up.oid,closure.oid}
    assert h.collect([])=={data.oid,up.oid,closure.oid}
    # Register and spill-slot roots both matter at a safepoint.
    h=Heap();reg=h.alloc();spill=h.alloc();junk=h.alloc()
    assert h.collect([reg,spill])=={junk.oid}
    # A fresh temporary must be protected before a subsequent allocation can GC.
    h=Heap();temp=h.alloc();assert h.collect([temp])==set()
    pair=h.alloc([temp]);assert h.collect([pair])==set()
    assert h.collect([])=={temp.oid,pair.oid}
    # Hand allocation of (a+b)*(c+d), 2-register machine with memory reload.
    for a in range(-2,3):
      for b in range(-2,3):
       for c in range(-2,3):
        for d in range(-2,3):
         r0=a;r1=b;r0=r0+r1;slot=r0
         r0=c;r1=d;r0=r0+r1;r1=slot;r0=r1*r0
         assert r0==(a+b)*(c+d)
    print('passed: nested frames result15/depth3; closure reachability, unreachable cycle, roots/spills/temporaries; 625 spill executions')
if __name__=='__main__':main()

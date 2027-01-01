"""Differential outputs, exceptions, and ordered effects across refactor steps."""
class Sink:
 def __init__(self,fail=None):self.events=[];self.fail=fail
 def save(self,total):
  self.events.append(('save',total))
  if self.fail=='save':raise OSError('save failed')
 def notify(self,total):
  self.events.append(('notify',total))
  if self.fail=='notify':raise RuntimeError('notify failed')
def legacy(raw,sink):
 qty=int(raw)
 if qty<1 or qty>100:raise ValueError('quantity')
 total=qty*125
 if qty>=10:total=total*9//10
 sink.save(total);sink.notify(total);return total

def parse(raw):
 qty=int(raw)
 if qty<1 or qty>100:raise ValueError('quantity')
 return qty
def amount(qty):return qty*125*9//10 if qty>=10 else qty*125

def step1(raw,sink):
 qty=parse(raw)
 total=qty*125
 if qty>=10:total=total*9//10
 sink.save(total);sink.notify(total);return total

def final(raw,sink):
 total=amount(parse(raw));sink.save(total);sink.notify(total);return total

def observe(fn,raw,fail):
 s=Sink(fail)
 try:out=('return',fn(raw,s))
 except Exception as e:out=('raise',type(e).__name__,str(e))
 return out,s.events

def main():
 inputs=[str(i) for i in range(-2,103)]+['','abc',' 10 ','+10','010','1.0',None]
 count=0
 for x in inputs:
  for fail in [None,'save','notify']:
   before=observe(legacy,x,fail)
   assert observe(step1,x,fail)==before
   assert observe(final,x,fail)==before;count+=1
 assert observe(final,'9',None)==(('return',1125),[('save',1125),('notify',1125)])
 assert observe(final,'10',None)[0]==('return',1125)
 assert observe(final,'11',None)[0]==('return',1237)
 assert observe(final,'10','save')[1]==[('save',1125)]
 assert observe(final,'10','notify')[1]==[('save',1125),('notify',1125)]
 assert observe(final,'0',None)[1]==[]
 # Incorrect algebra: rounding each discounted unit changes the result.
 assert 11*(125*9//10)!=amount(11)
 print(f'passed {count} scenarios across two steps; boundary oracles; effect order/failures;rounding mutation detected')
if __name__=='__main__':main()

class Cell:
 def __init__(self,value):self.value=value
class Env:
 def __init__(self,parent=None):self.parent=parent;self.names={}
 def define(self,name,value):self.names[name]=Cell(value);return self.names[name]
 def resolve(self,name):
  if name in self.names:return self.names[name]
  if self.parent is not None:return self.parent.resolve(name)
  raise NameError(name)
class Closure:
 def __init__(self,env,name):self.cell=env.resolve(name)
 def call(self,caller=None):return self.cell.value
root=Env();root.define('x',10);definition=Env(root);f=Closure(definition,'x')
assert f.call()==10
definition.define('x',20)
assert f.call()==10 and definition.resolve('x').value==20
caller=Env(root);caller.define('x',99);assert f.call(caller)==10
root.resolve('x').value=11;assert f.call()==11
snapshot=11;root.resolve('x').value=12;assert f.call()==12 and snapshot==11
def factory():
 env=Env();env.define('n',0)
 a=Closure(env,'n');b=Closure(env,'n')
 def inc():a.cell.value+=1;return a.call()
 return inc,b.call
inc,read=factory();inc2,read2=factory()
assert [inc(),inc(),read(),read2(),inc2(),read()]==[1,2,2,0,1,2]
try:Env().resolve('missing')
except NameError:pass
else:raise AssertionError('unbound name accepted')
print('PASS: stable lexical binding, caller shadowing, shared mutable cell, separate activations, escaping closure, unbound name')

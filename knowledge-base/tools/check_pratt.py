import re
class ParseError(Exception):pass
class Parser:
 def __init__(self,s):
  self.t=[]
  for m in re.finditer(r'\d+|\s+|.',s):
   x=m.group()
   if x.isspace():continue
   if not(x.isdecimal() or x in '+-*^();'):raise ParseError(('lex',m.start(),x))
   self.t.append((x,m.start()))
  self.t.append(('EOF',len(s)));self.i=0
 def peek(self):return self.t[self.i][0]
 def pop(self):x=self.peek();self.i+=1;return x
 def expr(self,minimum=0):
  x=self.peek()
  if x.isdecimal():self.pop();left=int(x)
  elif x=='-':self.pop();left=('neg',self.expr(25))
  elif x=='(':
   self.pop();left=self.expr()
   if self.peek()!=')':raise ParseError(('expected )',self.t[self.i]))
   self.pop()
  else:raise ParseError(('expected operand',self.t[self.i]))
  bp={'+':(10,11),'-':(10,11),'*':(20,21),'^':(30,30)}
  while self.peek() in bp:
   op=self.peek();l,r=bp[op]
   if l<minimum:break
   self.pop();left=(op,left,self.expr(r))
  return left
 def program(self):
  trees=[];errors=[]
  while self.peek()!='EOF':
   try:
    tree=self.expr()
    if self.peek()!=';':raise ParseError(('expected ;',self.t[self.i]))
    self.pop();trees.append(tree)
   except ParseError as e:
    errors.append(e.args)
    while self.peek() not in (';','EOF'):self.pop()
    if self.peek()==';':self.pop()
  return trees,errors
assert Parser('2+3*4;').program()==([('+',2,('*',3,4))],[])
assert Parser('10-3-2;').program()==([('-',('-',10,3),2)],[])
assert Parser('2^3^2;').program()==([('^',2,('^',3,2))],[])
assert Parser('-2^2;').program()==([('neg',('^',2,2))],[])
assert Parser('(2+3)*4;').program()==([('*',('+',2,3),4)],[])
t,e=Parser('1+;2*3; (4+5; 6;').program();assert t==[('*',2,3),6] and len(e)==2
assert len(Parser('1 2;').program()[1])==1
assert Parser('').program()==([],[])
try:Parser('1@2;')
except ParseError:pass
else:raise AssertionError('lexical error ignored')
print('PASS: precedence, associativity, unary, grouping, trailing tokens and two-error recovery')

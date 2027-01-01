def age(now):
    return max(max(0,102-99),10+(102-100))+(now-102)
assert age(140)==50 and age(150)==60
assert 60>age(140) and not 60>age(150)
def action(age, no_cache=False,no_store=False,variant=True):
    if no_store:return 'do_not_store'
    if not variant:return 'fetch_matching_variant'
    if no_cache or age>=60:return 'validate'
    return 'reuse'
assert action(50)=='reuse'
assert action(50,no_cache=True)=='validate'
assert action(0,no_store=True)=='do_not_store'
assert action(0,variant=False)=='fetch_matching_variant'
# Narrow single-variant model: a validation response changes metadata, not body.
cache={'etag':'"v1"','body':b'V1','max_age':60}
def validated(status,etag,body=None):
    if status==304:
        assert etag==cache['etag']
        cache['max_age']=120
    elif status==200:cache.update(etag=etag,body=body)
    else:raise ValueError(status)
validated(304,'"v1"');assert cache['body']==b'V1' and cache['max_age']==120
validated(200,'"v2"',b'V2');assert cache['body']==b'V2'
assert 3*2*40==240 and (1+3)*40==160
assert 5*2*40==400 and (1+5)*40==240
print('HTTP age boundaries, directive model, validation and connection costs passed')

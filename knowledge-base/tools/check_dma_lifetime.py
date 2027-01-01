from itertools import permutations

# Independent lifetime oracle: releasing while any user remains is unsafe.
safe = []
unsafe = []
for order in permutations(('stop_dma', 'finish_callback', 'free')):
    dma, callback = True, True
    violation = False
    for event in order:
        if event == 'stop_dma': dma = False
        elif event == 'finish_callback': callback = False
        else: violation |= dma or callback
    (unsafe if violation else safe).append(order)
assert len(safe) == 2 and len(unsafe) == 4
assert ('free', 'stop_dma', 'finish_callback') in unsafe
assert all(order[-1] == 'free' for order in safe)

# Explicit two-round protocol: completion is required before CPU synchronization.
def valid(events):
    state = 'cpu_unmapped'
    transitions = {('cpu_unmapped','map_submit'):'device',
                   ('device','complete'):'completed',
                   ('completed','sync_cpu'):'cpu_mapped',
                   ('cpu_mapped','modify'):'cpu_mapped',
                   ('cpu_mapped','sync_submit'):'device',
                   ('completed','unmap'):'cpu_unmapped',
                   ('cpu_unmapped','free'):'freed'}
    for event in events:
        state = transitions.get((state,event))
        if state is None: return False
    return True
trace = ['map_submit','complete','sync_cpu','modify','sync_submit','complete','unmap','free']
assert valid(trace)
assert not valid(['map_submit','sync_cpu'])
assert not valid(['map_submit','free'])
assert not valid(['map_submit','complete','modify'])
assert not valid(['map_submit','complete','unmap','unmap'])
assert 0x8000 + 1500 == 0x85dc
assert 0x8000 + 1499 == 0x85db
# Failure at each mapping position: only successful mappings enter cleanup.
for failure in range(3):
    mapped=[]
    for i in range(3):
        if i == failure: break
        mapped.append(i)
    cleanup=list(reversed(mapped))
    assert set(cleanup)==set(range(failure)) and failure not in cleanup
print('DMA lifetime: 2 safe/4 unsafe release orders; handoff and rollback checks passed')

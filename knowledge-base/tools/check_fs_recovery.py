from itertools import product
assert 12288+18*256==16896
assert divmod(18*256,4096)==(1,512)
assert divmod(5000,4096)==(1,904)
assert 4096-4090==6 and 20-6==14
old={'D':'unused','I':4096,'B':0};new={'D':'payload','I':8192,'B':1}
# For committed journal, replay complete after-images after any partial checkpoint.
for mask in product([0,1],repeat=3):
 disk={k:(new[k] if bit else old[k]) for k,bit in zip(old,mask)}
 disk.update(new);assert disk==new
 disk.update(new);assert disk==new
# No checkpoint before durable commit: an uncommitted log cannot alter old home blocks.
disk=old.copy();committed=False
if committed:disk.update(new)
assert disk==old
print('inode/block offsets and redo recovery states passed')

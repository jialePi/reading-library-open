#include <vector>
#include <algorithm>
#include <ranges>
#include <cassert>
#include <type_traits>
int main(){std::vector<int> v;v.reserve(8);assert(v.empty()&&v.capacity()>=8);v.push_back(10);auto p=&v[0];v.push_back(20);assert(p==&v[0]&&*p==10);auto cap=v.capacity();v.reserve(cap+1);assert(v.capacity()>cap&&v[0]==10); // do not inspect invalid p
std::vector<int>a{1,2,4,5,6};for(auto it=a.begin();it!=a.end();){if(*it%2==0)it=a.erase(it);else ++it;}assert((a==std::vector<int>{1,5}));
std::vector<int>b{1,2,4,5,6};auto tail=std::ranges::remove_if(b,[](int x){return x%2==0;});assert(b.size()==5);assert(std::distance(b.begin(),tail.begin())==2);b.erase(tail.begin(),tail.end());assert(b==a);
static_assert(std::is_same_v<decltype(std::ranges::find(std::vector<int>{1},1)),std::ranges::dangling>);
std::vector<int>c{3,1,2};auto view=c|std::views::filter([](int x){return x>1;});std::vector<int>d;for(int x:view)d.push_back(x);assert((d==std::vector<int>{3,2}));std::ranges::sort(c);assert((c==std::vector<int>{1,2,3}));}

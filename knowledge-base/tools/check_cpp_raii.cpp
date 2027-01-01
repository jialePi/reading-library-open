#include <cassert>
#include <memory>
#include <stdexcept>
#include <vector>
struct R {static inline int live=0; R(){++live;}~R(){--live;}};
struct Owner{std::unique_ptr<R> r=std::make_unique<R>();static inline int destroyed=0;Owner(){throw std::runtime_error("constructor");}~Owner(){++destroyed;}};
void replace(std::vector<int>& v,bool fail){auto candidate=v;candidate.push_back(3);if(fail)throw std::runtime_error("before commit");v.swap(candidate);}
int main(){try{Owner x;}catch(const std::runtime_error&){}assert(R::live==0);assert(Owner::destroyed==0);{auto a=std::make_unique<R>();auto b=std::move(a);assert(!a&&b&&R::live==1);}assert(R::live==0);std::vector<int> v{1,2};try{replace(v,true);}catch(const std::runtime_error&){}assert((v==std::vector<int>{1,2}));replace(v,false);assert((v==std::vector<int>{1,2,3}));}

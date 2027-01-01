#include <cassert>
#include <concepts>
#include <utility>
#include <string>
int kind(int&){return 1;}int kind(const int&){return 2;}int kind(int&&){return 3;}
template<class T>int pass(T&& x){return kind(std::forward<T>(x));}
template<class T>int lose(T&& x){return kind(x);}
template<class T>concept Incrementable=requires(T x){{++x}->std::same_as<T&>;};
template<Incrementable T>T inc(T x){return ++x;}
template<class T>constexpr int rank(T){return 0;}
template<std::integral T>constexpr int rank(T){return 1;}
template<std::signed_integral T>constexpr int rank(T){return 2;}
static_assert(Incrementable<int>);static_assert(!Incrementable<std::string>);
static_assert(rank(1)==2&&rank(1u)==1&&rank(1.5)==0);
#ifdef REJECT
void bad(){inc(std::string("x"));}
#endif
int main(){int n=4;const int c=5;assert(pass(n)==1);assert(pass(c)==2);assert(pass(6)==3);assert(lose(6)==1);assert(pass(std::move(n))==3);assert(n==4);assert(inc(4)==5);}

#include <thread>
#include <mutex>
#include <condition_variable>
#include <deque>
#include <cassert>
#include <future>
#include <stdexcept>
#include <atomic>
int main(){std::mutex m;std::condition_variable cv;std::deque<int> q;bool closed=false;int sum=0;
std::thread worker([&]{for(;;){std::unique_lock lock(m);cv.wait(lock,[&]{return closed||!q.empty();});if(q.empty())break;int x=q.front();q.pop_front();lock.unlock();sum+=x;}});
{std::lock_guard lock(m);q.push_back(1);q.push_back(2);q.push_back(3);closed=true;}cv.notify_all();worker.join();assert(sum==6&&q.empty());
try{std::lock_guard lock(m);throw std::runtime_error("x");}catch(const std::runtime_error&){}assert(m.try_lock());m.unlock();
auto future=std::async(std::launch::async,[]{throw std::runtime_error("task");return 0;});bool caught=false;try{(void)future.get();}catch(const std::runtime_error&){caught=true;}assert(caught);
std::atomic<int> data{0};std::atomic<bool> ready{false};std::thread producer([&]{data.store(42,std::memory_order_relaxed);ready.store(true,std::memory_order_release);});while(!ready.load(std::memory_order_acquire))std::this_thread::yield();assert(data.load(std::memory_order_relaxed)==42);producer.join();}

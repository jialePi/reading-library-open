# Kerrisk：子进程回收与退出状态 / Child reaping and exit status

父进程等待一个正常退出的子进程。想一想，子进程已经结束时，为什么父进程还需要读取它的状态？

## 核心知识 / Core ideas

子进程结束执行与父进程取得其结果是两件事。在通常的等待语义下，终止但尚未回收的子进程保留少量状态，称为僵尸进程；它不是仍在运行用户代码。waitpid可以等待指定子进程，并取得编码状态。先判断正常退出，才能按正常退出码解码；被信号终止应使用另一类判断。

English: A child finishing execution and its parent collecting the result are different events. Under ordinary waiting semantics, a terminated unreaped child retains status as a zombie, not running user code. Waitpid collects an encoded status for a selected child. Check normal exit before decoding an exit code; signal termination uses different predicates.

## 具体例子 / Example

启动当前Python解释器，让子进程以7退出，然后明确等待它。使用posix_spawn而非在多线程宿主中自行fork并执行复杂Python代码。示例只创建自己的子进程；若操作系统不提供该接口，会明确失败而非模拟成功。

English: Spawn the current Python interpreter, exit with seven, and explicitly wait. Posix_spawn avoids manually forking and running complex Python in a potentially multithreaded host. Only our own child is created. A missing platform interface is a failure, not a simulated success.

```python
import os
import sys
pid = os.posix_spawn(sys.executable,
    [sys.executable, '-c', 'raise SystemExit(7)'], os.environ.copy())
while True:
    try:
        waited, status = os.waitpid(pid, 0)
        break
    except InterruptedError:
        continue
assert waited == pid
assert os.WIFEXITED(status)
assert os.WEXITSTATUS(status) == 7
```

## 常见误区 / Pitfalls

不要把原始status整数直接当成退出码。正常退出不等于业务成功，7也是正常退出但通常表达失败；其业务含义由程序约定。这里使用阻塞等待，没有展示WNOHANG、停止/继续事件或自动回收配置，不能将例子泛化为完整进程管理器。

English: Raw status is not the exit code. Normal exit is not business success; seven is a normal exit value but often indicates failure by convention. This blocking example excludes WNOHANG, stop/continue events and automatic-reaping configurations; it is not a complete process manager.

## 三道自测及答案 / Three checks with answers

1. 退出码7说明子进程被信号杀死了吗？ *Does exit code seven mean a signal killed the child?*
2. 为什么按pid等待？ *Why wait by PID?*
3. 僵尸进程仍执行计算吗？ *Is a zombie computing?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 没有，示例是正常退出。 *No. This is normal exit.*
2. 明确收集本次创建的子进程，而非任意子进程。 *To collect this child rather than an arbitrary child.*
3. 不，它已终止，仅保留待收集状态。 *No. Execution ended and status awaits collection.*

</details>

### 先结束的就先被收集吗？ / Does completion order determine collection order?

父进程只启动 A、B 两个子进程，使用通常的阻塞等待语义，无自动回收。以下时刻只是逻辑时钟，忽略调度开销。

|时刻|事件|
|---|---|
|1|父进程明确等待 B|
|2|A 正常退出，退出码 7|
|5|B 正常退出，退出码 0|
|6|父进程明确等待 A|

画出两次等待返回的时间和结果。时刻 3，A 与父进程各处于什么状态？若第一步允许等待任意子进程，第二次仍在时刻 6 发起，改为等剩下的那个，顺序会怎样？

*Track both waits, including the state of A at time 3. Repeat with an unrestricted first wait and a second wait starting at time 6.*

<details>
<summary>核对变式 / Check the variation</summary>

指定 B 时，A 的结束不能满足等待条件。时刻 3，A 已终止、状态尚未被收集，父进程仍等待 B。时刻 5，第一次等待取得 B 的退出状态，解出退出码 0。时刻 6 等 A 可以立即取得保存的状态，解出 7。

若先等任意一个，时刻 2 就能取得 A 的状态。时刻 6 再取 B 的状态。两次的回收顺序变了，子进程实际结束的顺序没变。退出码 7 也不能直接当作等待函数返回的原始状态整数。

*Waiting specifically for B gives B at 5 and A at 6. Waiting for either gives A at 2 and B at 6. Termination and collection are separate events.*

</details>

<details>
<summary>编写依据与参考范围</summary>

The Linux Programming Interface 未下载；本文独立编写，不是原书摘要。依据[Linux waitpid手册](https://man7.org/linux/man-pages/man2/waitpid.2.html)核对退出状态与回收语义（2026-09-08）。程序等待一个正常退出的子进程，纸笔变式比较两个子进程的回收顺序。

English: The book is unavailable; this is an independent note, not a summary. The linked Linux manual was checked on 2026-09-08 for waiting and status decoding. The program waits for one normally exiting child. The paper exercise compares two children.

</details>

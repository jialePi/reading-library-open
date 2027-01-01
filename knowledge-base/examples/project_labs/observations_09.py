def net(buy, sell, units, entry, exit_fee):
    return (sell - buy) * units - entry - exit_fee

for cost in [1, 3, 5]:
    print(net(100, 102, 3, cost, cost))

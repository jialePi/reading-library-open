for scores in [[8, None, None, None], [3, 3, 3, 3]]:
    active = [v for v in scores if v is not None]
    print(len(active), sum(active) / len(active), sum(active) / len(scores))

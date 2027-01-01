rows = [("A", 2, 4), ("B", 3, 8), ("C", 5, 5)]
cutoff = 5
print([key for key, event, received in rows
       if event <= cutoff and received <= cutoff])

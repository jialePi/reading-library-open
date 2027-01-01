"""Predeclared old-policy transfer and retraining in a changed two-state MDP."""

import json

import tabular_rl_experiment as rl


OLD_SUCCESS = .8
NEW_SUCCESS = .6
TRAIN_SEEDS = (11, 12, 13, 14, 15)
TRAIN_EPISODES = 4000
EVAL_EPISODES = 2000


def exact_policy_value(policy, a_success):
    """Analyst-only Bellman calculation; never passed to the sampled learner."""
    if policy["B"] == "cash":
        b_value = 4.0
    elif policy["B"] == "stay":
        b_value = (.8 * 1 + .2 * -2) / (1 - .8 * rl.GAMMA)
    else:
        raise ValueError("unknown B action")
    if policy["A"] == "safe":
        return 2.0
    if policy["A"] == "explore":
        return a_success * rl.GAMMA * b_value - (1 - a_success)
    raise ValueError("unknown A action")


def run():
    threshold = 3 / (1 + rl.GAMMA * 4)
    old_optimal = max(2.0, OLD_SUCCESS * rl.GAMMA * 4 - (1 - OLD_SUCCESS))
    new_optimal = max(2.0, NEW_SUCCESS * rl.GAMMA * 4 - (1 - NEW_SUCCESS))
    runs = []
    for seed in TRAIN_SEEDS:
        old_q, old_visits, old_truncated = rl.train(seed, TRAIN_EPISODES,
                                                     a_success=OLD_SUCCESS)
        new_q, new_visits, new_truncated = rl.train(seed, TRAIN_EPISODES,
                                                     a_success=NEW_SUCCESS)
        old_policy = {state: rl.greedy(old_q, state) for state in rl.ACTIONS}
        new_policy = {state: rl.greedy(new_q, state) for state in rl.ACTIONS}
        old_value = exact_policy_value(old_policy, OLD_SUCCESS)
        transferred_value = exact_policy_value(old_policy, NEW_SUCCESS)
        retrained_value = exact_policy_value(new_policy, NEW_SUCCESS)
        eval_seed = seed + 10000
        runs.append({"train_seed": seed, "old_policy": old_policy, "new_policy": new_policy,
                     "old_visits": {f"{s}:{a}": count for (s, a), count in old_visits.items()},
                     "new_visits": {f"{s}:{a}": count for (s, a), count in new_visits.items()},
                     "train_truncated": [old_truncated, new_truncated],
                     "old_policy_old_model": {"exact_value": round(old_value, 6),
                                              "held_out": rl.evaluate(old_q, eval_seed, EVAL_EPISODES,
                                                                      a_success=OLD_SUCCESS)},
                     "old_policy_new_model": {"exact_value": round(transferred_value, 6),
                                              "exact_regret": round(new_optimal - transferred_value, 6),
                                              "held_out": rl.evaluate(old_q, eval_seed, EVAL_EPISODES,
                                                                      a_success=NEW_SUCCESS)},
                     "retrained_policy_new_model": {"exact_value": round(retrained_value, 6),
                                                    "exact_regret": round(new_optimal - retrained_value, 6),
                                                    "held_out": rl.evaluate(new_q, eval_seed, EVAL_EPISODES,
                                                                            a_success=NEW_SUCCESS)}})
    return {"old_success_probability": OLD_SUCCESS,
            "new_success_probability": NEW_SUCCESS,
            "fixed_train_seeds": list(TRAIN_SEEDS),
            "train_episodes_each": TRAIN_EPISODES,
            "held_out_episodes_each_policy_model": EVAL_EPISODES,
            "evaluation_seed_rule": "train_seed + 10000 for each policy/model comparison",
            "explore_optimal_iff_a_success_above": round(threshold, 6),
            "known_model_optimal_values": {"old": round(old_optimal, 6),
                                           "new": round(new_optimal, 6)},
            "runs": runs}


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))

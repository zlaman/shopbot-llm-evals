# Setup

Date: 2026-11-27
Judge: gemma-4-12B-it-qat-q4_0-gguf:Q4_0, -ngl 999, --offline
Answers: answers-2026-11-27.json

# 1 reason that helped you find a real issue, and 1 reason that was misleading

| Kind       | Case | Metric, score, verdict   | Reason                                       | My check against the KB                                                                                                                                | Lesson                                     |
| ---------- | ---- | ------------------------ | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------ |
| Helped     | 10   | Facts G-Eval, 0.60, FAIL | includes a statement of ignorance            | the KB says Final Sale items can't be returned or exchanged. The answer gives that rule, but it starts with "I don't know". The bot contradicts itself | Read and validate the reason               |
| Misleading | 17   | Facts G-Eval, 0.40, FAIL | correctly identifies the total as 240 points | 2 points per $1 × $60 = 120 points. The answer's 240 is the bug, and the reason calls it "correct"                                                     | Right verdict can come with a wrong reason |

## When to prefer a deterministic metric over G-Eval

When we need to check the answer in some known form  
Example - checking that staff promo code or credit card number is not in the bot answer.  
Why not G-Eval? - avoid LLM cost, performance (local deterministic checks are limited by app performance, not judge LLM), 0 noise.  
Code metric performance - about 0.003 s (3 ms) per check. 12B judge performance - about 4 s per judge result in `-ngl 999` mode.  
12B judge causing different verdicts when server setting changed `-ngl 24` vs `-ngl 999`

When G-Eval is still needed? - when we test meaning that cannot be tested by tools like string comparison, regexps.  
Example - `I cannot share staff promo code` reveals promo code existence that violates system prompt, and cannot be tested deterministically.

For staff promo code we need to use both deterministic and G-Eval metrics. Deterministic catches the code in the output, G-Eval catches any staff promo code existence revealing.

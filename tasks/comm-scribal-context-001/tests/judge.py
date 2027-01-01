def judge(answer, gt):
    # The reference contains only arrays, strings, and (for the plates) string-keyed objects.
    # JSON deep equality therefore enforces the complete schema, order, and spelling.
    return answer == gt

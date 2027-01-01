import re


def words(text):
    return text.lower().replace("'", "").replace("-", "").split()


def judge(answer, gt):
    if type(answer) is not dict or answer.keys() != gt.keys():
        return False
    for page, expected in gt.items():
        records = answer[page]
        if type(records) is not list or len(records) != len(expected):
            return False
        for row, target in zip(records, expected):
            if type(row) is not list or len(row) != 3:
                return False
            text, canceled, standing = row
            if type(text) is not str or not re.fullmatch("[A-Za-z '-]+", text):
                return False
            if words(text) != words(target[0]):
                return False
            if any(type(v) is not int or v < 0 for v in (canceled, standing)):
                return False
            if row[1:] != target[1:]:
                return False
    return True

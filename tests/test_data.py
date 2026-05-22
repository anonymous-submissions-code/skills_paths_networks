import networkx as nx

test_catalog = {
    "academic_english": {
        "AE_100": {
            "description": "description",
            "recommended_prereq": None,
            "required_prereq": None,
        },
        "AE_200": {
            "description": "description",
            "recommended_prereq": None,
            "required_prereq": ["AE_100", "AE_200"],
        },
        "AE_300": {
            "description": "description",
            "recommended_prereq": ["AE_100"],
            "required_prereq": None,
        },
        "AE_500": {
            "description": "description",
            "recommended_prereq": None,
            "required_prereq": None,
        },
    },
    "mathematics": {
        "MA_100": {
            "description": "description",
            "recommended_prereq": None,
            "required_prereq": None,
        },
        "MA_200": {
            "description": "description",
            "recommended_prereq": None,
            "required_prereq": ["MA_100"],
        },
        "MA_300": {
            "description": "description",
            "recommended_prereq": ["MA_200"],
            "required_prereq": None,
        },
        "MA_500": {
            "description": "description",
            "recommended_prereq": None,
            "required_prereq": None,
        },
    },
}

test_complete_catalog = {
    "AE_100": {
        "description": "description",
        "recommended_prereq": None,
        "required_prereq": None,
    },
    "AE_200": {
        "description": "description",
        "recommended_prereq": None,
        "required_prereq": ["AE_100", "AE_200"],
    },
    "AE_300": {
        "description": "description",
        "recommended_prereq": ["AE_100"],
        "required_prereq": None,
    },
    "AE_500": {
        "description": "description",
        "recommended_prereq": None,
        "required_prereq": None,
    },
    "MA_100": {
        "description": "description",
        "recommended_prereq": None,
        "required_prereq": None,
    },
    "MA_200": {
        "description": "description",
        "recommended_prereq": None,
        "required_prereq": ["MA_100"],
    },
    "MA_300": {
        "description": "description",
        "recommended_prereq": ["MA_200"],
        "required_prereq": None,
    },
    "MA_500": {
        "description": "description",
        "recommended_prereq": None,
        "required_prereq": None,
    },
}
test_merge_labels = {"i": ["i is i"], "j": ["j is j", "j is is j"]}
test_reverse_merge_labels = {"i is i": "i", "j is j": "j", "j is is j": "j"}
test_course_knowledge_dict = {
    "dept_A": {"I": ["i"], "J": ["j", "k"]},
    "dept_B": {"K": ["i is i", "m"], "H": "h"},
}
test_course_knowledge_dict = {
    "dept_A": {"I": ["i"], "J": ["j", "k", "q", "p"], "Z": ["j", "z"]},
    "dept_B": {"K": ["i is i", "m"], "H": "h"},
    "dept_C": {"L": ["j is is j"]},
    "dept_D": {"M": ["j is j"], "N": ["k", "j"]},
}
test_merged_knowledge_course_dict = {
    "dept_A": {"I": ["i"], "J": ["j", "k", "q", "p"], "Z": ["j", "z"]},
    "dept_B": {"K": ["i", "m"], "H": ["h"]},
    "dept_C": {"L": ["j"]},
    "dept_D": {"M": ["j"], "N": ["k", "j"]},
}
test_course_graph = nx.DiGraph()
test_course_graph.add_edges_from(
    [("I", "J"), ("I", "L"), ("J", "K"), ("I", "H"), ("M", "N")]
)
test_course_graph.add_node("Z")

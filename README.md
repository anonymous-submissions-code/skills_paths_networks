# Skills Path Networks
This repository accompanies Skills Paths Networks:  A first-principles approach to create skills descriptions for occupations and employees.

# Creating python environment

Run the following commands to create the python environment needed for this repository:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

# Running tests

From the base directory run the following

```
coverage run --include=utils/build_networks.py -m unittest tests.build_tests.TestBuildCourseNetwork
coverage report -m utils/build_networks.py
```

# Replication results

The course catalogs are publicly accessible at each university; however, scripts used to consolidate the catalogs are found in `catalog_scripts/utils/catalog_parsers.py`

# Building the networks

When running the test there are sample data found in `tests/test_data.py`, which replicate the process. Course catalogs need to be in the following format, this format is created using our provided course catalog parsing scripts:

```python
{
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
    }
}
```

After parsing course descriptions, the output should take the following format

```python
    {"<department_name>": {"<course_name>": ["<list of topics>"], ...},...}
```

To run a complete build of all university networks run the following

```bash
python build_university_networks.py   --method weighted_null_non_du  \
                                      --cut_off 1 \
                                      --pi 0.6 \
                                      --p_value 0.01 \
                                      --bonferroni_p_value 0.25 \
                                      --cut_point 1 \
                                      --catalogs_path "path to saved catalogs" \
                                      --course_dict_path "path to saved course dictionaries" \
                                      --merged_labels_path "path to merged labels" \
                                      --save_path "path to save networks" \
                                      --keep_dept_labels
```
import numpy as np
import pandas as pd
from typing import Tuple, Union
import random, itertools
from scipy.stats import chi2, chisquare
from collections import Counter
from utils.uni_helpers import determine_to_keep_course


def build_department_knowledge_lists(data: dict, school: str) -> dict:
    """Used to build the department knowledge lists.

    Args:
        data (dict): data to look at
        school (str): The school of the knowledge, used for determining what courses to keep

    Returns:
        dict: key = department, value = list of k in that department
    """
    return_dict = {}

    for department, courses in data.items():
        return_dict[department] = []
        for c, k in courses.items():
            if determine_to_keep_course(school=school, course=c):
                if k:
                    cleaned_k = [i.lower() for i in k]
                    return_dict[department].extend(cleaned_k)

    return return_dict


def build_knowledge_to_course_dict(
    data: dict, school: str, number_cutoff: int = 4, nums_to_look_at: int = 1
) -> Tuple[dict, dict]:
    """Looks at each course and returns a two dictionaries. The first
    contains knowledge as the key and a list of courses with that knowledge.
    The second contains the knowledge as the key and a list of departments with
    that knowledge

    Args:
        data (dict): knowledge to course dictionary made from parsing websites
        school (str) Used for associating rules with determining what to keep
        number_cutoff (int, optional) The course number cutoff. Make a very large number if it does not matter Defaults to 4.
        nums_to_look_at (int, optional) How many digits you need to look at and could very from university to university. Defaults to 1.

    Returns:
        Tuple[dict,dict]: knowledge to course, knowledge to department dictionaries
    """

    k_to_course = {}
    k_to_department = {}

    for department, courses in data.items():
        for course, knowledges in courses.items():

            if determine_to_keep_course(school, course):
                if knowledges:
                    for k in knowledges:
                        k = k.lower()
                        if k not in k_to_course:
                            k_to_course[k] = [course]
                            k_to_department[k] = [department]
                        else:
                            k_to_course[k].append(course)
                            k_to_department[k].append(department)

    return k_to_course, k_to_department


def department_course_count(
    data: dict, course: bool = True, cutoff: int = 2
) -> Tuple[dict, dict, dict, dict]:
    """Looks at the data provided, either knowledges to courses or departments and then returns a tuple of 4 dictionaries.
    First is a total length, second is a length of unique, third actual values, fourth unique values

    Args:
        data (dict): knowledges to courses or departments
        course (bool, optional): if it is course (True) departments (False). Defaults to True.
        cutoff (int, optional): cut off. Defaults to 2.

    Returns:
        Tuple[dict, dict, dict, dict]: The knowledge is the key. First is a total length, second is a length of unique, third actual values, fourth unique values
    """
    return_count_dict = {}
    return_unique_count_dict = {}
    return_value_dict = {}
    return_unique_value_dict = {}

    if course:
        for k, courses in data.items():
            courses_with_k = [c.split("_")[0] for c in courses]
            if len(courses_with_k) >= cutoff:
                return_count_dict[k] = len(courses_with_k)
                return_unique_count_dict[k] = len(set(courses_with_k))
                return_value_dict[k] = courses_with_k
                return_unique_value_dict[k] = list(set(courses_with_k))

    else:
        for k, departments in data.items():
            if len(departments) >= cutoff:
                return_count_dict[k] = len(departments)
                return_unique_count_dict[k] = len(set(departments))
                return_value_dict[k] = departments
                return_unique_value_dict[k] = list(set(departments))

    return (
        return_count_dict,
        return_unique_count_dict,
        return_value_dict,
        return_unique_value_dict,
    )


def determine_number_of_departments(data: dict, school: str) -> set:
    """Creates a list of codes for a university

    Args:
        data (dict): knowledge course dict
        school (str): The school of the knowledge, used for determining what courses to keep


    Returns:
        set: code labels for the school
    """
    return_list = []
    for d, courses in data.items():
        all_courses = list(courses.keys())
        for c in all_courses:
            if determine_to_keep_course(school=school, course=c):
                return_list.append(c.split("_")[0])

    return set(return_list)


def determine_course_counts_in_departments(
    data: dict, number_cutoff: int = 4, nums_to_look_at: int = 1
) -> Tuple[dict, dict]:
    """Determines the number of courses per department to generate possible null hypothesis values.

    Args:
        data (dict): data to look at
        number_cutoff (int, optional) The course number cutoff. Make a very large number if it does not matter Defaults to 4.
        nums_to_look_at (int, optional) How many digits you need to look at and could very from university to university. Defaults to 1.

    Returns:
        Tuple[dict,dict]: The first dict is department: total, second is department: percent
    """

    return_dict = {}
    return_prob_dict = {}
    total = 0

    for d, courses in data.items():
        return_dict[d] = 0
        all_courses = list(courses.keys())
        for c in all_courses:
            if int(c.split("_")[1][0:nums_to_look_at]) <= number_cutoff:
                return_dict[d] += 1
                total += 1

    for d, t in return_dict.items():
        if t > 0:
            return_prob_dict[d] = t / total

    return return_dict, return_prob_dict


def determine_department_occurrence_ratio(
    data: dict, cutoff: int = 1
) -> Tuple[dict, dict]:
    """Used to determine a ratio of unique departments to total departments. If it is 1,
    Then each occurrence is in a different department

    Args:
        data (dict): knowledge to department dictionary
        cutoff (int, optional): cutoff number (>). Defaults to 1.

    Returns:
        Tuple[dict,dict]: dictionary of proportion and of counts. The knowledge is the key
    """
    return_dict = {}
    return_count_dict = {}

    for k, departments in data.items():
        if len(departments) > cutoff:
            return_count_dict[k] = {
                "unique": len(set(departments)),
                "total": len(departments),
            }
            return_dict[k] = (
                return_count_dict[k]["unique"] / return_count_dict[k]["total"]
            )

    return return_dict, return_count_dict


def create_count_pmf_cdf(data: dict) -> Tuple[dict, dict]:
    """Takes one of the count dictionaries and returns
    a pmf and cdf

    Args:
        data (dict): one of the count dictionaries

    Returns:
        Tuple[dict,dict]: the pmf, the cdf
    """
    pmf = {}
    cdf = {}

    distribution_list = [v for v in data.values()]
    uv, uc = np.unique(distribution_list, return_counts=True)
    probs = uc / np.sum(uc)
    sum_probs = np.cumsum(probs)

    for idx, v in enumerate(uv):
        pmf[v] = probs[idx]
        cdf[v] = sum_probs[idx]

    return pmf, cdf


def random_placement_of_k_to_dept(k_to_department: dict, value_dict: dict) -> list:
    """Takes the knowledges to departments and then randomly samples the total number of assignments to departments to get the
    number of unique departments to the total number of departments.

    Args:
        k_to_department (dict): _description_
        value_dict (dict): _description_

    Returns:
        list: _description_
    """
    all_departments = []
    sample_values = []

    for v in k_to_department.values():
        all_departments.extend(v)

    for k, v in value_dict.items():
        sample_dept = np.random.choice(all_departments, v["total"], replace=False)
        sample_prop = len(set(sample_dept)) / v["total"]
        sample_values.append(sample_prop)

    return sample_values


def random_placement_of_k_to_dept_no_replacement(
    k_to_department: dict, value_dict: dict, dept_count_cutoff: int = 1
) -> list:
    """Takes the knowledges to departments and then randomly samples the total number of assignments to departments to get the
    number of unique departments to the total number of departments. Each iteration the randomly sampled departments are removed from
    the list of available departments.

    Args:
        k_to_department (dict): _description_
        value_dict (dict): _description_

    Returns:
        list: _description_
    """
    all_departments = []
    sample_values = []

    for v in k_to_department.values():
        if len(v) >= dept_count_cutoff:
            all_departments.extend(v)

    shuffled_keys = list(value_dict.keys())
    random.shuffle(shuffled_keys)
    shuffled_dict = {s: value_dict[s] for s in shuffled_keys}

    for k, v in shuffled_dict.items():

        if v["total"] >= dept_count_cutoff:
            sample_dept = np.random.choice(all_departments, v["total"], replace=False)

            # remove random sampled departments from the list
            for s in sample_dept:
                all_departments.remove(s)

            sample_prop = len(set(sample_dept)) / v["total"]
            sample_values.append(sample_prop)

        else:
            pass

    return sample_values


def var_hypothesis_test(data: list, sigma_squared_0: Union[int, float] = 1) -> dict:
    """Used to perform a hypothesis test for the variance in rank.


    Args:
        data (list): Ranks for knowledge in each department
        sigma_squared_0 (Union[int,float], optional): null hypothesis value. Defaults to 1.

    Returns:
        dict: {mean,statistic,p_value}
    """
    n = len(data)
    df = n - 1
    sample_variance = np.var(data, ddof=1)
    sample_mean = np.mean(data)
    chi_squared_stat = (n - 1) * sample_variance / sigma_squared_0
    p_value = 1 - chi2.cdf(chi_squared_stat, df)

    return {
        "mean": sample_mean,
        "var": sample_variance,
        "statistic": chi_squared_stat,
        "p_value": p_value,
    }


def k_ranker(data: list) -> dict:
    """List of knowledge from a department

    Args:
        data (list): List of knowledge

    Returns:
        dict: The rank of knowledge with ties getting the same rank
    """

    counts = Counter(data)
    sorted_counts = sorted(set(counts.values()), reverse=True)
    count_to_rank = {count: rank for rank, count in enumerate(sorted_counts, 1)}
    rank_dict = {key: count_to_rank[value] for key, value in counts.items()}

    return rank_dict


def generate_goodness_of_fit_obs(
    value_dict: dict, k_to_department: dict, department_probs: dict
) -> dict:
    """Generates the input needed for a goodness of fit test.

    Args:
        value_dict (dict): knowledge: {'unique': value, 'total': value}
        k_to_department (dict): knowledge:[list of departments]
        department_probs (dict): {department:prob,....}

    Returns:
        dict: {knowledge:{observed:[],expected:[]},...}
    """
    observation_dict = {}
    all_probs = list(department_probs.values())

    for k, counts in value_dict.items():

        observation_dict[k] = {"expected": [i * counts["total"] for i in all_probs]}

        uv, uc = np.unique(k_to_department[k], return_counts=True)

        observed = []
        for d in department_probs.keys():
            if d in uv:
                observed.append(int(uc[uv == d][0]))
            else:
                observed.append(0)

        observation_dict[k]["observed"] = observed

    return observation_dict


def create_null_distribution(pi: float, num_departments: int) -> list:
    """Used to generate a null distribution

    Args:
        pi (float): The probability of category 1
        num_departments (int): number of departments

    Returns:
        list: a list of probabilities with a length num_departments, [pi,(1-pi)/(num_departments - 1),...]
    """

    size = num_departments
    non_pi = (1 - pi) / (size - 1)
    probs = [pi]
    for _ in range(1, size):
        probs.append(non_pi)

    return probs


def create_observed_values_simple(data: dict, num_departments: int) -> list:
    """Takes a list of departments a knowledge is in, and returns a list of
    counts followed by 0's

    Args:
        data (dict): list of departments
        num_departments (int): number of departments

    Returns:
        list: list of counts
    """
    uv, uc = np.unique(data, return_counts=True)
    values = np.zeros(num_departments)
    uc_sorted = sorted(uc, reverse=True)
    for idx, v in enumerate(uc_sorted):
        values[idx] = v
    return list(values)


def generate_simple_goodness_of_fit_obs(
    value_dict: dict, null_probs: list, k_to_department: dict, num_departments: int
) -> dict:
    """_summary_

    Args:
        value_dict (dict): _description_
        null_probs (list): _description_
        k_to_department (dict): _description_
        num_departments (int): _description_

    Returns:
        dict: _description_
    """
    simple_gof_obs = {}

    for k, counts in value_dict.items():
        simple_gof_obs[k] = {
            "expected": [i * counts["total"] for i in null_probs],
            "observed": create_observed_values_simple(
                k_to_department[k], num_departments
            ),
        }

    return simple_gof_obs


def determine_knowledges_to_remove_simple_cut(
    count_k_occurrence_dict: dict, cut_point: int = 5
) -> set:
    """Looks at the knowledge count occurrences and removes knowledges
    with a unique department cut off above a a certain threshold.

    Args:
        count_k_occurrence_dict (dict): counts of knowledges at a university
        cut_point (int, optional): count cut off. Defaults to 5.

    Returns:
        set: a set of knowledges to remove from the networks
    """
    k_to_remove = []
    for k, c in count_k_occurrence_dict.items():
        if c["unique"] >= cut_point:
            k_to_remove.append(k)
    return set(k_to_remove)


def determine_knowledges_to_remove(
    num_departments: int,
    count_k_occurrence_dict: dict,
    k_to_department: dict,
    pi: float = 0.5,
    p_value: float = 0.05,
) -> set:
    """Creates a list of knowledges to not include in your network

    Args:
        num_departments (int): number of codes at a university
        count_k_occurrence_dict (dict): {'unique':n, 'total':t} for every knowledge
        k_to_department (dict): {knowledge:[list of departments]}. This is to make the list of observed values
        pi (float, optional): null hypothesis value. Defaults to 0.5.
        p_value (float, optional): significance level. Defaults to 0.05.

    Returns:
        set: set of knowledges to not include in network
    """

    null_probs = create_null_distribution(pi=pi, num_departments=num_departments)
    gof_simple_obs = generate_simple_goodness_of_fit_obs(
        count_k_occurrence_dict, null_probs, k_to_department, num_departments
    )

    simple_gof_test_results = pd.DataFrame()
    idx = 0
    for k, observations in gof_simple_obs.items():
        chi_stat, chi_p_value = chisquare(
            observations["observed"], observations["expected"]
        )
        simple_gof_test_results.at[idx, "knowledge"] = k
        simple_gof_test_results.at[idx, "chi_stat"] = chi_stat
        simple_gof_test_results.at[idx, "chi_p_value"] = chi_p_value
        simple_gof_test_results.at[idx, "unique"] = count_k_occurrence_dict[k]["unique"]
        simple_gof_test_results.at[idx, "total"] = count_k_occurrence_dict[k]["total"]
        simple_gof_test_results.at[idx, "ratio"] = (
            count_k_occurrence_dict[k]["unique"] / count_k_occurrence_dict[k]["total"]
        )
        idx += 1
    filtered_df = simple_gof_test_results[
        simple_gof_test_results["chi_p_value"] <= p_value
    ]

    filtered_df = filtered_df[filtered_df["ratio"] >= pi]

    remove_knowledge_list = set(filtered_df["knowledge"].tolist())

    return remove_knowledge_list


### using a weighted null distribution by department ###
def department_closeness(data: dict, denominator_union: bool = True) -> dict:
    """determines how related department labels are by shared knowledge

    Args:
        data (dict): {dept:[<list of knowledge>]}

    Returns:
        dict: {dept:{other_dept: relatedness,...},...}
    """

    tuples = itertools.combinations(list(data.keys()), 2)
    comparison_dict = {}

    for pair in tuples:

        set_0 = set(data[pair[0]])
        set_1 = set(data[pair[1]])
        try:
            if denominator_union:
                value = len(set_0.intersection(set_1)) / len(set_0.union(set_1))
            else:
                value = len(set_0.intersection(set_1)) / len(set_1)
            if pair[0] not in comparison_dict:
                comparison_dict[pair[0]] = {pair[1]: value}
            else:
                comparison_dict[pair[0]][pair[1]] = value

            if pair[1] not in comparison_dict:
                comparison_dict[pair[1]] = {pair[0]: value}
            else:
                comparison_dict[pair[1]][pair[0]] = value
        except:
            continue

    return comparison_dict


def determine_weighted_null(dept_relationships: dict, null_value: float) -> dict:
    """_summary_

    Args:
        dept_relationships (dict): _description_
        null_value (float): _description_

    Returns:
        dict: _description_
    """

    null_distribution = {}

    for dept, relationships in dept_relationships.items():
        null_distribution[dept] = {}
        null_distribution[dept][dept] = null_value

        total_v = 0

        for v in relationships.values():
            if v > 0:
                total_v += v

        # add for cases where the department has no shared knowledges
        if total_v != 0:
            for k, v in relationships.items():
                if v > 0:
                    null_distribution[dept][k] = (v / total_v) * (1 - null_value)
        else:
            null_distribution[dept][dept] = 1

    return null_distribution


def generate_goodness_of_fit_weighted_obs(
    dept: str,
    dept_k_list: dict,
    count_dict: dict,
    null_models: dict,
    k_to_department: dict,
) -> dict:
    """generates the expected and observed observations

    Args:
        dept (str): dept name
        dept_k_list (dict): {dept:[<list of knowledges>],...}
        count_dict (dict): {knowledge:{counts},...}
        null_models (dict):  Null distributions returned from determine_weighted_null function
        k_to_department (dict): {knowledge:[<departments>],...}

    Returns:
        dict: _description_
    """

    observation_dict = {}

    null_model = null_models[dept]

    for k in dept_k_list[dept]:
        if k not in count_dict:
            continue
        observation_dict[k] = {
            "expected": [i * count_dict[k]["total"] for i in list(null_model.values())]
        }

        uv, uc = np.unique(k_to_department[k], return_counts=True)

        observed_values = []

        for idx, d in enumerate(null_model.keys()):
            if d in uv:
                observed_values.append(int(uc[uv == d][0]))
            else:
                observed_values.append(0)

        observation_dict[k]["observed"] = observed_values

    return observation_dict


def conducted_weighted_null_gof_tests(
    values: dict,
    k_unique_props: dict,
    dept: str,
    count_k_occurrence_dict: dict,
    null_value: float,
) -> pd.DataFrame:
    """conducts a GoF test for the weighted null distributions

    Args:
        values (dict): expected and observed counts
        k_unique_props (dict): unique depts to total depts
        dept (str): dept name
        count_k_occurrence_dict (dict): dictionary with unique and total counts
        null_value (float): null value used for removing unnecessary tests

    Returns:
        pd.DataFrame: dataframe of results
    """

    test_results = pd.DataFrame()
    idx = 0

    for k, observations in values.items():

        if k_unique_props[k] > null_value:
            chi_stat, chi_p_value = chisquare(
                observations["observed"], observations["expected"]
            )
            test_results.at[idx, "knowledge"] = k
            test_results.at[idx, "dept"] = dept
            test_results.at[idx, "chi_stat"] = chi_stat
            test_results.at[idx, "chi_p_value"] = chi_p_value
            test_results.at[idx, "unique"] = count_k_occurrence_dict[k]["unique"]
            test_results.at[idx, "total"] = count_k_occurrence_dict[k]["total"]
            test_results.at[idx, "ratio"] = k_unique_props[k]
            idx += 1

    return test_results


def run_weighted_null_test(
    department_knowledge_lists: dict,
    count_k_occurrence_dict: dict,
    department_null_distributions: dict,
    k_to_department: dict,
    prop_k_occurrence_dict: dict,
    null_value: float,
) -> pd.DataFrame:
    """Determines the p-values for tests using the GoF for weighted null distributions

    Args:
        department_knowledge_lists (dict): {dept:[<list of knowledges>],...}
        count_k_occurrence_dict (dict): {knowledge:{counts},...}
        department_null_distributions (dict): Null distributions returned from determine_weighted_null function
        k_to_department (dict): {knowledge:[<list of departments>],...}
        prop_k_occurrence_dict (dict): {knowledge:unique/total,...}
        null_value (float): null hypothesis value

    Returns:
        pd.DataFrame: data frame with the results
    """

    all_results = pd.DataFrame()
    gof_obs = {}

    for dept in department_knowledge_lists.keys():
        gof_obs[dept] = generate_goodness_of_fit_weighted_obs(
            dept=dept,
            dept_k_list=department_knowledge_lists,
            count_dict=count_k_occurrence_dict,
            null_models=department_null_distributions,
            k_to_department=k_to_department,
        )

    for dept, observations in gof_obs.items():
        test_df = conducted_weighted_null_gof_tests(
            values=observations,
            k_unique_props=prop_k_occurrence_dict,
            dept=dept,
            count_k_occurrence_dict=count_k_occurrence_dict,
            null_value=null_value,
        )
        all_results = pd.concat([all_results, test_df])

    # apply Bonferroni correction based on the number of occurrences
    knowledge_counts = all_results["knowledge"].value_counts().to_dict()
    all_results["bonferroni_p_value"] = all_results.apply(
        lambda row: min(row["chi_p_value"] * knowledge_counts[row["knowledge"]], 1),
        axis=1,
    )

    return all_results

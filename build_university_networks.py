import pickle, logging, argparse
from pathlib import Path
from tqdm import tqdm
import utils.build_networks as bn
import utils.stat_tests as st

# set logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    force=True,
)


def build_all_networks(
    method: str = "simple",
    cut_off: int = 1,
    pi: float = 0.5,
    p_value: float = 0.05,
    bonferroni_p_value: float = 0.25,
    cut_point: int = 5,
    catalogs_path: str = "university_data/saved_catalogs",
    course_dict_path: str = "university_data/saved_course_dicts",
    merged_labels_path: str = "university_data/saved_merge_runs/all_merge_labels_march.pkl",
    save_path: str = "saved_university_networks",
    testing: bool = False,
    denominator_union: bool = True,
    keep_dept_labels: bool = False,
    **kwargs,
) -> None:
    """Creates all the university networks based on some criteria

    Args:
        method (str, optional): method to use to create a knowledge exclusion list. Defaults to "simple".
        cut_off (int, optional): Used to streamline the number of tests needed. For count_cut method this becomes 0. Defaults to 1.
        pi (float, optional): null distribution starting value. Defaults to 0.5.
        p_value (float, optional): significance level. Defaults to 0.05.
        bonferroni_p_value (float, optional): significance level for multiple testing. Defaults to 0.25.
        cut_point (int, optional): use for the count_cut method. Defaults to 5.

    Raises:
        ValueError: If you do not provide a valid method, "simple","weighted_null","count_cut", None
    """

    logging.info("Running with parameters:")
    logging.info("method: {}".format(method))
    logging.info("cut_off: {}".format(cut_off))
    logging.info("pi: {}".format(pi))
    logging.info("p_value: {}".format(p_value))
    logging.info("bonferroni_p_value: {}".format(bonferroni_p_value))
    logging.info("cut_point: {}".format(cut_point))
    logging.info("denominator_union: {}".format(denominator_union))
    logging.info("keep_dept_labels: {}".format(keep_dept_labels))

    if kwargs:
        logging.info("Unused kwargs: {}".format(kwargs))

    # load labels for merging
    with open(merged_labels_path, "rb") as file:
        all_merge_labels = pickle.load(file)

    reverse_merge_labels = bn.build_reverse_merge_dict(all_merge_labels)

    # create dictionary of paths to data needed for building networks
    path = Path(catalogs_path)
    files = [str(p) for p in path.glob("*.pkl")]
    files = sorted(files)
    schools = [f.split("/")[-1].split(".pkl")[0] for f in files]

    knowledge_path = Path(course_dict_path)
    knowledge_files = [str(p) for p in knowledge_path.glob("*.pkl")]
    knowledge_files = sorted(knowledge_files)

    school_info_dict = {}
    for idx, school in enumerate(schools):
        school_info_dict[school] = {
            "catalog": files[idx],
            "knowledge_dict": knowledge_files[idx],
        }

    for school in tqdm(schools):

        if school == "purdue":
            continue

        if testing:
            if school != "gmu":
                continue

        logging.info("Running school: {}".format(school))

        with open(school_info_dict[school]["catalog"], "rb") as file:
            catalog = pickle.load(file)
        with open(school_info_dict[school]["knowledge_dict"], "rb") as file:
            knowledge_course_dict = pickle.load(file)

        if school == "sdsu":
            knowledge_course_dict.pop("WMNST")

        merged_knowledge_course_dict = bn.merge_labels_in_knowledge_dict(
            knowledge_course_dict, reverse_merge_labels
        )

        department_knowledge_lists = st.build_department_knowledge_lists(
            merged_knowledge_course_dict, school=school
        )

        k_to_course, k_to_department = st.build_knowledge_to_course_dict(
            merged_knowledge_course_dict, school=school
        )

        prop_k_occurrence_dict, count_k_occurrence_dict = (
            st.determine_department_occurrence_ratio(k_to_department, cutoff=cut_off)
        )

        department_set = st.determine_number_of_departments(
            merged_knowledge_course_dict, school=school
        )

        num_departments = len(department_set)

        if method == "simple":
            knowledges_to_exclude = st.determine_knowledges_to_remove(
                num_departments=num_departments,
                count_k_occurrence_dict=count_k_occurrence_dict,
                k_to_department=k_to_department,
                pi=pi,
                p_value=p_value,
            )
        elif method == "count_cut":
            knowledges_to_exclude = st.determine_knowledges_to_remove_simple_cut(
                count_k_occurrence_dict=count_k_occurrence_dict, cut_point=cut_point
            )

        elif method in ["weighted_null_du", "weighted_null_non_du"]:

            department_relatedness = st.department_closeness(
                department_knowledge_lists, denominator_union=denominator_union
            )

            department_null_distributions = st.determine_weighted_null(
                department_relatedness, null_value=pi
            )

            weighted_gof_results = st.run_weighted_null_test(
                department_knowledge_lists=department_knowledge_lists,
                count_k_occurrence_dict=count_k_occurrence_dict,
                department_null_distributions=department_null_distributions,
                k_to_department=k_to_department,
                prop_k_occurrence_dict=prop_k_occurrence_dict,
                null_value=pi,
            )

            filtered_knowledge = weighted_gof_results.groupby("knowledge")[
                "bonferroni_p_value"
            ].apply(lambda x: (x <= bonferroni_p_value).all())

            knowledges_to_exclude = set(
                filtered_knowledge[filtered_knowledge].index.tolist()
            )
        elif method == "none":
            knowledges_to_exclude = set()
        else:
            raise ValueError("invalid method: {}".format(method))

        # Save excluded knowledges
        with open(
            "{}/excluded_k_by_uni/{}/{}_pi_{}_bonferroni_{}.txt".format(
                save_path, method, school, pi, bonferroni_p_value
            ),
            "w",
        ) as file:
            for item in knowledges_to_exclude:
                file.write(f"{item}\n")

        complete_catalog = bn.consolidate_catalog(catalog)

        course_graph = bn.build_course_network(
            complete_catalog, school=school, add_standalone=True
        )

        course_knowledge_course_dict = bn.create_knowledge_course_dict(
            merged_knowledge_course_dict,
            course_graph,
            knowledges_to_exclude,
            include_dept=keep_dept_labels,
        )
        # with open("test.pkl", "wb") as file:
        #     pickle.dump(course_knowledge_course_dict, file)

        if keep_dept_labels:
            knowledge_graph = bn.create_linear_knowledge_graph_with_dept_labels(
                course_knowledge_course_dict, course_graph
            )
        else:
            knowledge_graph = bn.create_linear_knowledge_graph(
                course_knowledge_course_dict, course_graph
            )

        cleaned_knowledge_graph = bn.update_edge_direction(knowledge_graph)

        knowledge_dag = bn.remove_cycles(
            cleaned_knowledge_graph, remove_short_edge=False, debug=False
        )

        if keep_dept_labels:
            with open(
                "{}/with_dept_labels/{}/{}_pi_{}_bonferroni_{}.pkl".format(
                    save_path, method, school, pi, bonferroni_p_value
                ),
                "wb",
            ) as file:
                pickle.dump(knowledge_dag, file)

        else:
            with open(
                "{}/{}/{}_pi_{}_bonferroni_{}.pkl".format(
                    save_path, method, school, pi, bonferroni_p_value
                ),
                "wb",
            ) as file:
                pickle.dump(knowledge_dag, file)


def main(**kwargs):
    build_all_networks(**kwargs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Build various university networks using optional parameters."
    )

    parser.add_argument(
        "--method", type=str, default="simple", help="Method to use (default: simple)"
    )
    parser.add_argument(
        "--cut_off", type=int, default=1, help="Cut off distance (default: 1)"
    )
    parser.add_argument("--pi", type=float, default=0.5, help="Pi value (default: 0.5)")
    parser.add_argument(
        "--p_value", type=float, default=0.05, help="P-value (default: 0.05)"
    )
    parser.add_argument(
        "--bonferroni_p_value",
        type=float,
        default=0.25,
        help="Bonferroni P-value (default: 0.25)",
    )
    parser.add_argument(
        "--cut_point", type=int, default=5, help="Cut point (default: 5)"
    )

    parser.add_argument(
        "--catalogs_path",
        type=str,
        default="university_data/saved_catalogs",
        help="Path to saved catalogs",
    )

    parser.add_argument(
        "--course_dict_path",
        type=str,
        default="university_data/saved_course_dicts",
        help="Path to saved course dictionary",
    )

    parser.add_argument(
        "--merged_labels_path",
        type=str,
        default="university_data/saved_merge_runs/all_merge_labels_march.pkl",
        help="Path to saved merged labels",
    )

    parser.add_argument(
        "--save_path",
        type=str,
        default="saved_university_networks",
        help="Path to save university networks",
    )

    parser.add_argument(
        "--testing", action="store_true", default=False, help="Run in testing mode"
    )

    parser.add_argument(
        "--denominator_union",
        action="store_true",
        default=False,
        help="Run in with the distribution being having a union denominator mode",
    )

    parser.add_argument(
        "--keep_dept_labels",
        action="store_true",
        default=False,
        help="If you want the networks to have their department labels kept",
    )

    args = parser.parse_args()
    main(**vars(args))

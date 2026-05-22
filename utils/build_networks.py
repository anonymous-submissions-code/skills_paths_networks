import networkx as nx
import logging

from utils.uni_helpers import determine_to_keep_course

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

handler = logging.StreamHandler()
formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
handler.setFormatter(formatter)

logger.addHandler(handler)
logger.propagate = False  # prevent duplicate logging


def create_knowledge_course_dict(
    knowledge_course_dict: dict,
    course_graph: nx.digraph,
    k_to_exclude: set,
    include_dept: bool = True,
) -> dict:
    """Creates the knowledge dict for courses you are interested in

    Args:
        knowledge_course_dict (dict): complete knowledge dictionary
        course_graph (nx.digraph): course graph with nodes of interest

    Returns:
        dict: cleaned knowledge dict
    """
    complete_knowledge_course_dict = {}

    if not include_dept:

        # put all knowledge to lower case
        for value in knowledge_course_dict.values():
            cleaned_knowledge_dict = {}
            for course, knowledges in value.items():
                if isinstance(knowledges, list):
                    temp = [i.lower() for i in knowledges]
                    temp_2 = [i for i in temp if i not in k_to_exclude]
                    cleaned_knowledge_dict[course] = temp_2
                else:
                    cleaned_knowledge_dict[course] = None
            complete_knowledge_course_dict = {
                **complete_knowledge_course_dict,
                **cleaned_knowledge_dict,
            }

    else:

        for dept_label, value in knowledge_course_dict.items():
            cleaned_knowledge_dict = {}
            for course, knowledges in value.items():
                if isinstance(knowledges, list):
                    temp = [i.lower() for i in knowledges]
                    temp_2 = [i for i in temp if i not in k_to_exclude]
                    cleaned_knowledge_dict[course] = {
                        "knowledge": temp_2,
                        "dept": dept_label,
                    }
                else:
                    cleaned_knowledge_dict[course] = None
            complete_knowledge_course_dict = {
                **complete_knowledge_course_dict,
                **cleaned_knowledge_dict,
            }

    final_knowledge_course_dict = {}
    for course, knowledge in complete_knowledge_course_dict.items():
        if course in set(course_graph.nodes()):
            final_knowledge_course_dict[course] = knowledge

    return final_knowledge_course_dict


def determine_undergrad(course_name: str, school) -> bool:
    """Determines if a course is undergraduate or not

    Args:
        course_name (str): Name of course
        cut_off (int, optional): course number cutoff, can very by school. Defaults to 4.

    Returns:
        bool: True if it is undergrad False otherwise
    """

    return determine_to_keep_course(school=school, course=course_name)

    # course_num = course_name.split("_")[1]
    # if int(course_num[0:cut_off_size]) <= cut_off:
    #     return True
    # else:
    #     return False


# def determine_standalone(information: dict, school: str):
#     if school == "gmu":
#         if not information["recommended_prereq"] and not information["required_prereq"]:
#             return True
#     return False


def build_course_network(
    data: dict, school: str, add_standalone: bool = False
) -> nx.DiGraph:
    """Builds the network for courses. Currently the function only uses undergrad courses.
    If you want it to be something other than undergrad adjust the cut_off value

    Args:
        data (dict): dictionary of a university catalog
        school (str): The name of the school, needed for determining undergraduate courses
        add_standalone (bool): If you want to add nodes without any pre_request. defaults to False

    Returns:
        nx.DiGraph: directed course graph
    """
    g = nx.DiGraph()

    for course, information in data.items():

        if determine_undergrad(course, school):

            if "recommended_prereq" in information:
                if information["recommended_prereq"]:
                    for r_p in information["recommended_prereq"]:
                        if determine_undergrad(r_p, school):
                            if r_p != course:
                                g.add_edge(r_p, course)

                if information["required_prereq"]:
                    for r_p in information["required_prereq"]:
                        if determine_undergrad(r_p, school):
                            if r_p != course:
                                g.add_edge(r_p, course)
            if "prerequisites" in information:
                if information["prerequisites"]:
                    for r_p in information["prerequisites"]:
                        if determine_undergrad(r_p, school):
                            if r_p != course:
                                g.add_edge(r_p, course)

        if add_standalone:
            if course not in g:
                if determine_undergrad(course, school):
                    g.add_node(course)

    return g


def create_knowledge_graph(data: dict, degree_g: nx.DiGraph) -> nx.DiGraph:
    """creates a knowledge graph where a the knowledges in and between courses are fully connected.

    Args:
        data (dict): Dictionary with the key being the course, and the value being the list of knowledge gained from that course
        degree_g (nx.DiGraph): The network that connects the courses

    Returns:
        nx.DiGraph: A directed graph of knowledge
    """

    k_g = nx.DiGraph()

    for course, knowledge in data.items():

        if knowledge:
            num_k = len(knowledge)
            for idx, k in enumerate(knowledge):
                for i in range(idx + 1, num_k):
                    if k_g.add_edge(k, knowledge[i]):
                        k_g[k][knowledge[i]]["weight"] += 1
                    else:
                        k_g.add_edge(k, knowledge[i], weight=1)

        else:
            continue

    for course, knowledge in data.items():

        if knowledge:

            if course in degree_g:
                successors = degree_g.successors(course)

                for s in successors:
                    successor_knowledge = data[s]

                    if successor_knowledge:
                        for c_k in knowledge:
                            for s_k in successor_knowledge:

                                if c_k != s_k:
                                    if k_g.has_edge(c_k, s_k):
                                        k_g[c_k][s_k]["weight"] += 1
                                    else:
                                        k_g.add_edge(c_k, s_k, weight=1)

                    else:
                        continue

            else:
                continue

        else:
            continue

    return k_g


def create_linear_knowledge_graph(data: dict, degree_g: nx.DiGraph) -> nx.DiGraph:
    """Creates a linear knowledge graph.

    Args:
        data (dict): Dictionary with the key being the course, and the value being the list of knowledge gained from that course
        degree_g (nx.DiGraph): The network that connects the courses

    Returns:
        nx.DiGraph: A directed graph of knowledge
    """

    k_g = nx.DiGraph()

    # add linear connections within the course
    for course, knowledge in data.items():

        # determine if there is knowledge
        if knowledge:

            num_k = len(knowledge)

            # add edges sequentially
            for idx, k in enumerate(knowledge):

                if idx == num_k - 1:
                    break

                if k_g.add_edge(k, knowledge[idx + 1]):
                    k_g[k][knowledge[idx + 1]]["weight"] += 1
                else:
                    k_g.add_edge(k, knowledge[idx + 1], weight=1)

        else:
            continue

    # add linear connections between courses
    for course, knowledge in data.items():

        if knowledge:

            if course in degree_g:
                successors = degree_g.successors(course)

                for s in successors:
                    successor_knowledge = data[s]

                    if successor_knowledge:

                        c_k = knowledge[-1]
                        s_k = successor_knowledge[0]

                        if c_k == s_k:
                            continue

                        if k_g.has_edge(c_k, s_k):
                            k_g[c_k][s_k]["weight"] += 1
                        else:
                            k_g.add_edge(c_k, s_k, weight=1)

                    else:
                        continue

            else:
                continue

        else:
            continue

    return k_g


def create_linear_knowledge_graph_with_dept_labels(
    data: dict, degree_g: nx.DiGraph
) -> nx.DiGraph:
    """Creates a linear knowledge graph.

    Args:
        data (dict): Dictionary with the key being the course, and the value being the list of knowledge gained from that course
        degree_g (nx.DiGraph): The network that connects the courses

    Returns:
        nx.DiGraph: A directed graph of knowledge
    """

    k_g = nx.DiGraph()

    # add linear connections within the course
    for course, course_info in data.items():

        # determine if there is knowledge
        if course_info:
            knowledge = course_info["knowledge"]
            dept_value = course_info["dept"]

            num_k = len(knowledge)

            # add edges sequentially
            for idx, k in enumerate(knowledge):

                if k == "european union consumer experience":
                    print(dept_value)

                if idx == num_k - 1:
                    # I still need to add the node to
                    # provide the department attribute
                    if not k_g.has_node(k):
                        k_g.add_node(k, dept=[dept_value])
                    else:
                        k_g.nodes[k]["dept"].append(dept_value)
                    break

                # TODO add node with attribute
                if not k_g.has_node(k):
                    k_g.add_node(k, dept=[dept_value])
                else:
                    k_g.nodes[k]["dept"].append(dept_value)

                # TODO add node with attribute
                if not k_g.has_node(knowledge[idx + 1]):
                    k_g.add_node(knowledge[idx + 1], dept=[dept_value])
                else:
                    k_g.nodes[knowledge[idx + 1]]["dept"].append(dept_value)

                if k_g.add_edge(k, knowledge[idx + 1]):
                    k_g[k][knowledge[idx + 1]]["weight"] += 1
                else:
                    k_g.add_edge(k, knowledge[idx + 1], weight=1)

        else:
            continue

    # add linear connections between courses
    for course, course_info in data.items():

        if course_info:

            knowledge = course_info["knowledge"]
            dept_value = course_info["dept"]

            if len(knowledge) == 0:
                continue

            if course in degree_g:
                successors = degree_g.successors(course)

                for s in successors:
                    try:
                        successor_knowledge = data[s]["knowledge"]
                    except:
                        successor_knowledge = None

                    if successor_knowledge:
                        try:
                            c_k = knowledge[-1]
                        except:
                            return c_k, s, knowledge, course
                        s_k = successor_knowledge[0]

                        if c_k == s_k:
                            continue

                        if k_g.has_edge(c_k, s_k):
                            k_g[c_k][s_k]["weight"] += 1
                        else:
                            k_g.add_edge(c_k, s_k, weight=1)

                    else:
                        continue

            else:
                continue

        else:
            continue

    return k_g


def update_edge_direction(g: nx.DiGraph) -> nx.DiGraph:
    """Updates the edge direction based on the weights

    Args:
        g (nx.DiGraph): Starting directed graph with potential bidirectional edges

    Returns:
        nx.DiGraph: graph without bidirectional edges
    """

    new_g = nx.DiGraph()
    new_g.add_nodes_from(g.nodes(data=True))
    processed_edges = set()

    for u, v, data in g.edges(data=True):

        if (v, u) in g.edges and (v, u) not in processed_edges:

            weight_uv = data["weight"]
            weight_vu = g[v][u]["weight"]

            if weight_uv > weight_vu:
                new_g.add_edge(u, v, weight=weight_uv - weight_vu)
            elif weight_vu > weight_uv:
                new_g.add_edge(v, u, weight=weight_vu - weight_uv)

            processed_edges.add((u, v))
            processed_edges.add((v, u))

        elif (v, u) not in g.edges:
            new_g.add_edge(u, v, weight=data["weight"])

    return new_g


def can_add_edge_without_cycle(g, u, v) -> bool:
    """Check if adding edge (u, v) will create a cycle."""
    return not nx.has_path(g, v, u)


def remove_cycles(
    g: nx.DiGraph,
    remove_short_edge: bool = False,
    add_new_edges: bool = True,
    debug: bool = True,
) -> nx.DiGraph:
    """This is designed to remove cycles from the networks to make them DAGs

    Args:
        g (nx.DiGraph): Directed graph with or without cycles
        remove_short_edge (bool, optional): If you have a shorter path when removing a cycle by adding a new edge, you remove the shorter path. Defaults to False.
        add_new_edges (bool, optional): If you want to add paths after you remove edges. Defaults to True
        debug (bool, optional): used to print out every edge removed or not added. Defaults to True

    Returns:
        nx.DiGraph: DAG
    """

    count = 0
    not_count = 0
    g = g.copy()

    try:
        while True:
            cycle = nx.find_cycle(g, orientation="original")

            # determine all nodes in the cycle
            cycle_nodes = {u for u, v, _ in cycle} | {v for u, v, _ in cycle}

            # remove the edge
            edge_to_remove = cycle[-1][0:2]

            # determine nodes that cause the cycle
            rep_node = edge_to_remove[1]
            ending_node = edge_to_remove[0]
            removing_weight = g[ending_node][rep_node]["weight"]

            # determine node successors
            rep_node_successors = set([n for n in g.successors(rep_node)])

            # remove cycle edge
            g.remove_edge(*edge_to_remove)
            if debug:
                logging.info("Removing edge {}".format(edge_to_remove))
            count += 1

            # determine new connections if you want them
            if add_new_edges:
                for node in rep_node_successors - cycle_nodes:
                    if g.has_edge(ending_node, node):
                        g[ending_node][node]["weight"] += removing_weight
                    else:
                        # determine if this edge will add a new cycle
                        if can_add_edge_without_cycle(g, ending_node, node):
                            g.add_edge(ending_node, node, weight=removing_weight)
                            if remove_short_edge:
                                g.remove_edge(rep_node, node)
                        else:
                            not_count += 1
                            if debug:
                                logging.info(
                                    "Did not add edge {} -> {}".format(
                                        ending_node, node
                                    )
                                )
    except:
        nx.NetworkXNoCycle

    logging.info("removed {} edges. Did not add {} edges".format(count, not_count))
    return g


def consolidate_catalog(data: dict) -> dict:
    """Used to consolidate a university catalog that has
    courses under parent names

    Args:
        data (dict): catalog data

    Returns:
        dict: data with all courses aggregated
    """
    complete_catalog = {}
    for value in data.values():
        complete_catalog = {**complete_catalog, **value}

    return complete_catalog


def build_reverse_merge_dict(data: dict) -> dict:
    """Takes the merge label dictionary and reverses it to make
    the cleaning faster

    Args:
        data (dict): {knowledge_1:[knowledge_match_1, knowledge_match_2,...]

    Returns:
        dict: The reversed of what is provided.
    """
    reverse_dict = {}

    for key, values in data.items():
        for v in values:
            reverse_dict[v] = key

    return reverse_dict


def merge_labels_in_knowledge_dict(data: dict, reverse_merge: dict) -> dict:
    """applies merged labels

    Args:
        data (dict): knowledge course dict
        reverse_merge (dict): the reverse merge list for faster look up

    Returns:
        dict: updated reversed merge dict
    """

    merged_dict = {}

    for dept, courses in data.items():

        merged_dict[dept] = {}

        for course, knowledges in courses.items():
            merged_k = []

            # check if there are any
            if knowledges:
                for k in knowledges:
                    k = k.lower()
                    if k not in reverse_merge:
                        merged_k.append(k)
                    else:
                        merged_k.append(reverse_merge[k])

                merged_dict[dept][course] = merged_k
            else:
                merged_dict[dept][course] = knowledges

    return merged_dict

# tests/test_build_networks.py

import unittest
import networkx as nx
import utils.build_networks as bn

from tests.test_data import *


class TestBuildCourseNetwork(unittest.TestCase):
    def test_combined_course_catalog(self):
        """
        Tests the consolidate_catalog function from the bn module by comparing the output with an expected result.
        """
        complete_catalog = bn.consolidate_catalog(test_catalog)
        print(complete_catalog == test_complete_catalog)
        self.assertEqual(complete_catalog, test_complete_catalog)

    def test_build_course_network(self):
        """
        Tests the build_reverse_merge_dict function by passing in a test input and checking if the output matches the expected result.
        """
        school = "gmu"

        # Call the function
        graph = bn.build_course_network(
            test_complete_catalog, school, add_standalone=True
        )

        self.assertEqual(
            list(graph.edges),
            [
                ("AE_100", "AE_200"),
                ("AE_100", "AE_300"),
                ("MA_100", "MA_200"),
                ("MA_200", "MA_300"),
            ],
        )
        self.assertEqual(
            list(graph.nodes),
            ["AE_100", "AE_200", "AE_300", "MA_100", "MA_200", "MA_300"],
        )

    def test_revers_merge_labels(self):
        """This code tests the build_reverse_merge_dict function from the bn module.

        It passes test_merge_labels as input and checks if the output matches the expected result test_reverse_merge_labels
        """
        reverse_dict = bn.build_reverse_merge_dict(test_merge_labels)
        self.assertEqual(reverse_dict, test_reverse_merge_labels)

    def test_create_linear_knowledge_graph(self):
        """This code tests the create_linear_knowledge_graph function.

        It creates a knowledge graph from a course dictionary and a course graph, then asserts that the resulting graph has the expected nodes and edges with their corresponding weights.

        The test case is checking if the create_linear_knowledge_graph function correctly creates a linear knowledge graph where knowledges are connected in a linear sequence within and between courses.
        """

        test_course_knowledge_course_dict = bn.create_knowledge_course_dict(
            test_merged_knowledge_course_dict, test_course_graph, set(["q", "p"])
        )
        print("$$$:", test_course_knowledge_course_dict)
        graph = bn.create_linear_knowledge_graph_with_dept_labels(
            test_course_knowledge_course_dict, test_course_graph
        )

        expected_nodes = ["i", "j", "k", "z", "m", "h"]
        self.assertCountEqual(list(graph.nodes), expected_nodes)

        expected_edges = [
            ("j", "k", {"weight": 2}),
            ("j", "z", {"weight": 1}),
            ("k", "j", {"weight": 1}),
            ("k", "i", {"weight": 1}),
            ("i", "m", {"weight": 1}),
            ("i", "j", {"weight": 2}),
            ("i", "h", {"weight": 1}),
        ]

        self.assertCountEqual(list(graph.edges(data=True)), expected_edges)

    def test_update_edge_direction(self):
        """This code snippet is a unit test for the update_edge_direction function.

        It creates a knowledge graph, then updates the edge directions based on weights, and finally asserts that the resulting graph has the expected edges with their corresponding weights.
        """
        test_course_knowledge_course_dict = bn.create_knowledge_course_dict(
            test_merged_knowledge_course_dict, test_course_graph, set(["q", "p"])
        )
        graph = bn.create_linear_knowledge_graph_with_dept_labels(
            test_course_knowledge_course_dict, test_course_graph
        )
        test_cleaned_knowledge_graph = bn.update_edge_direction(graph)

        expected_edges = [
            ("j", "k", {"weight": 1}),
            ("j", "z", {"weight": 1}),
            ("k", "i", {"weight": 1}),
            ("i", "m", {"weight": 1}),
            ("i", "j", {"weight": 2}),
            ("i", "h", {"weight": 1}),
        ]
        self.assertCountEqual(
            list(test_cleaned_knowledge_graph.edges(data=True)), expected_edges
        )

    def test_remove_cycles(self):
        """This is a unit test for the remove_cycles function.

        It creates a knowledge graph, updates edge directions, and then removes cycles from the graph. The test asserts that the resulting graph (test_knowledge_dag) has the expected edges with their corresponding weights, indicating that cycles have been successfully removed.
        """
        test_course_knowledge_course_dict = bn.create_knowledge_course_dict(
            test_merged_knowledge_course_dict, test_course_graph, set(["q", "p"])
        )
        graph = bn.create_linear_knowledge_graph_with_dept_labels(
            test_course_knowledge_course_dict, test_course_graph
        )
        test_cleaned_knowledge_graph = bn.update_edge_direction(graph)
        test_knowledge_dag = bn.remove_cycles(
            test_cleaned_knowledge_graph, remove_short_edge=False, debug=True
        )

        expected_edges = [
            ("j", "k", {"weight": 1}),
            ("j", "z", {"weight": 1}),
            ("k", "h", {"weight": 1}),
            ("k", "m", {"weight": 1}),
            ("i", "m", {"weight": 1}),
            ("i", "h", {"weight": 1}),
            ("i", "j", {"weight": 2}),
        ]

        self.assertCountEqual(list(test_knowledge_dag.edges(data=True)), expected_edges)
        # self.assertEqual(
        #     list(test_knowledge_dag.edges(data=True)),
        #     [
        #         ("j", "k", {"weight": 1}),
        #         ("j", "z", {"weight": 1}),
        #         ("k", "i", {"weight": 1}),
        #         ("i", "m", {"weight": 1}),
        #         ("i", "h", {"weight": 1}),
        #         ("i", "z", {"weight": 2}),
        #     ],
        # )


if __name__ == "__main__":
    unittest.main()

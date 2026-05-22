import networkx as nx
import unittest
import utils.combine_uni as cb


class TestCombineGraphsSumWeights(unittest.TestCase):
    def test_combine_two_graphs(self):

        graph1 = nx.Graph()
        graph1.add_edge("A", "B", weight=3)
        graph1.add_edge("B", "C", weight=2)

        graph2 = nx.Graph()
        graph2.add_edge("A", "B", weight=2)
        graph2.add_edge("B", "C", weight=1)
        graph2.add_edge("B", "D", weight=1)

        combined_graph = cb.combine_graphs_sum_weights(graph1, graph2)

        self.assertEqual(combined_graph.get_edge_data("A", "B")["weight"], 5)
        self.assertEqual(combined_graph.get_edge_data("B", "C")["weight"], 3)
        self.assertEqual(combined_graph.get_edge_data("B", "D")["weight"], 1)

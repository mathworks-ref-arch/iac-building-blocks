# Copyright 2026 The MathWorks, Inc.
"""Unit tests for the release README data in release.py."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import release  # noqa: E402


class ReadmeDataTest(unittest.TestCase):

    def test_parameter_without_description(self):
        # Descriptions are optional in CloudFormation.
        template = {
            "Mappings": {"RegionMap": {"us-east-1": {"AMI": "ami-0east"}}},
            "Parameters": {"Size": {"Type": "String", "Default": "small"}},
        }
        data = release.readme_data(template, "R2026b", "https://example.com/t.json")
        self.assertEqual(data["parameters"], [{"name": "Size", "label": "Size", "description": ""}])


if __name__ == '__main__':
    unittest.main()

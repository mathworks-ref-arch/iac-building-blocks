# Copyright 2026 The MathWorks, Inc.
"""Unit tests for publish_template.py, against moto's S3 (no AWS calls)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

import boto3
from moto import mock_aws

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import publish_template as pt  # noqa: E402

BUCKET = 'release-bucket'
KEY = 'R2026b/aws-matlab-template.json'
REPO = 'example-org/example-repo'
RUN_ID = 2000
BODY = b'{"AWSTemplateFormatVersion": "2010-09-09"}'
OLD_BODY = b'{"old": true}'
FAKE_ENV = {'AWS_ACCESS_KEY_ID': 'testing', 'AWS_SECRET_ACCESS_KEY': 'testing',
            'AWS_DEFAULT_REGION': 'us-east-1'}


class S3Test(unittest.TestCase):
    """Each test gets an empty moto S3 with the release bucket in it."""

    def setUp(self):
        for patch in (mock.patch.dict(os.environ, FAKE_ENV), mock_aws()):
            patch.start()
            self.addCleanup(patch.stop)
        self.s3 = boto3.client('s3', region_name='us-east-1')
        self.s3.create_bucket(Bucket=BUCKET)

    def put_existing(self, metadata, body=OLD_BODY):
        self.s3.put_object(Bucket=BUCKET, Key=KEY, Body=body, Metadata=metadata)

    def stored(self):
        obj = self.s3.get_object(Bucket=BUCKET, Key=KEY)
        return obj['Body'].read(), obj['Metadata']


class PublishTest(S3Test):
    def run_publish(self):
        result, _ = pt.publish(self.s3, BODY, BUCKET, KEY, REPO, RUN_ID)
        return result

    def assert_ours(self):
        self.assertEqual(self.stored(), (BODY, {pt.RUN_ID_KEY: str(RUN_ID), pt.REPOSITORY_KEY: REPO}))

    def test_new_key_is_created(self):
        self.assertEqual(self.run_publish(), 'created')
        self.assert_ours()

    def test_object_without_metadata_is_replaced(self):
        self.put_existing({})
        self.assertEqual(self.run_publish(), 'replaced')
        self.assert_ours()

    def test_older_run_is_replaced(self):
        self.put_existing({pt.RUN_ID_KEY: str(RUN_ID - 1), pt.REPOSITORY_KEY: REPO})
        self.assertEqual(self.run_publish(), 'replaced')
        self.assert_ours()

    def test_same_run_is_replaced_on_rerun(self):
        self.put_existing({pt.RUN_ID_KEY: str(RUN_ID), pt.REPOSITORY_KEY: REPO})
        self.assertEqual(self.run_publish(), 'replaced')
        self.assert_ours()

    def test_newer_run_of_other_repository_is_replaced(self):
        self.put_existing({pt.RUN_ID_KEY: str(RUN_ID + 1), pt.REPOSITORY_KEY: 'example-org/other'})
        self.assertEqual(self.run_publish(), 'replaced')
        self.assert_ours()

    def test_non_integer_run_id_is_replaced(self):
        self.put_existing({pt.RUN_ID_KEY: 'unknown', pt.REPOSITORY_KEY: REPO})
        self.assertEqual(self.run_publish(), 'replaced')
        self.assert_ours()

    def test_newer_run_is_refused(self):
        newer = {pt.RUN_ID_KEY: str(RUN_ID + 1), pt.REPOSITORY_KEY: REPO}
        self.put_existing(newer)
        with self.assertRaisesRegex(pt.PublishError, f'newer run {RUN_ID + 1}'):
            self.run_publish()
        self.assertEqual(self.stored(), (OLD_BODY, newer))

    def test_change_during_replace_is_not_overwritten(self):
        self.put_existing({})
        head_object = self.s3.head_object

        def head_then_outside_write(**kwargs):
            current = head_object(**kwargs)
            self.put_existing({}, body=b'{"outside": true}')
            return current

        with mock.patch.object(self.s3, 'head_object', side_effect=head_then_outside_write):
            with self.assertRaisesRegex(pt.PublishError, 'changed while publishing'):
                self.run_publish()
        self.assertEqual(self.stored(), (b'{"outside": true}', {}))

    def test_other_errors_are_raised(self):
        with self.assertRaises(pt.ClientError):
            pt.publish(self.s3, BODY, 'missing-bucket', KEY, REPO, RUN_ID)


class MainTest(S3Test):
    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        template = os.path.join(tmp.name, 'template.json')
        with open(template, 'wb') as fh:
            fh.write(BODY)
        self.output = os.path.join(tmp.name, 'github_output')
        env = {'GITHUB_OUTPUT': self.output, 'GITHUB_RUN_ID': str(RUN_ID), 'GITHUB_REPOSITORY': REPO}
        argv = ['publish_template.py', '--template-file', template, '--bucket', BUCKET, '--key', KEY]
        for patch in (mock.patch.dict(os.environ, env), mock.patch.object(sys, 'argv', argv)):
            patch.start()
            self.addCleanup(patch.stop)

    def test_outputs_written(self):
        pt.main()
        with open(self.output) as fh:
            lines = fh.read().splitlines()
        self.assertEqual(lines, [f'template_url=https://{BUCKET}.s3.amazonaws.com/{KEY}', 'result=created'])

    def test_refusal_exits_nonzero(self):
        self.put_existing({pt.RUN_ID_KEY: str(RUN_ID + 1), pt.REPOSITORY_KEY: REPO})
        with self.assertRaises(SystemExit) as cm:
            pt.main()
        self.assertEqual(cm.exception.code, 1)
        self.assertFalse(os.path.exists(self.output))


if __name__ == '__main__':
    unittest.main()

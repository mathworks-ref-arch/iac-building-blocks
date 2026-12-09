## Publish Release Template (`actions/publish-release-template`)

### Overview
This action writes a compiled release template to a fixed S3 key, so the template URL of a release stays the same across updates. It creates the key if it doesn't exist and otherwise replaces the current object, unless a newer run of the same repository wrote it.

### The Workflow
1. **Create:** Writes the template with `If-None-Match: *`, which only succeeds if the key doesn't exist yet.
2. **Replace:** If the key exists, reads the object's metadata. If a newer run of the same repository wrote it, the action fails without writing. Otherwise it writes with `If-Match` on the ETag it just read, so an object whose content changes in the meantime is never overwritten.
3. **Outputs:** Sets the template URL and whether the key was created or replaced.

The object carries `github-run-id` and `github-repository` metadata, which is what later runs compare against. Objects without that metadata are replaced. A re-run of the same run replaces its own object, so a failed job can be re-run safely.

The ETag only changes with the content, so a write by another run that keeps the same content but changes the metadata isn't detected. Runs that publish to the same key must not run at the same time: the release module (`module-aws-release.yml`) runs one release per repository and MATLAB version at a time.

### Inputs & Outputs
| Input | Required | Description |
| :--- | :---: | :--- |
| `template_file` | Yes | Path to the compiled release template. |
| `bucket` | Yes | S3 bucket to publish to. |
| `key` | Yes | Object key, e.g. `R2026b/aws-matlab-template.json`. |
| `region` | No | Region of the bucket. Defaults to `us-east-1`. |
| `python_version` | No | Python version for the publish script. Defaults to `3.11`. |

**Outputs:**
* `template_url`: `https://<bucket>.s3.amazonaws.com/<key>`.
* `result`: `created` or `replaced`.

### Permissions
The credentials in the job (for example from `aws-actions/configure-aws-credentials`) need, on the key:
* `s3:PutObject`
* `s3:GetObject`, to read the metadata of an existing object

`s3:ListBucket` isn't needed. The object is written without an ACL, so the bucket policy decides who can read it.

### Example Usage
```yaml
- name: Publish Release Template
  id: publish_template
  uses: mathworks-ref-arch/iac-building-blocks/.github/actions/publish-release-template@main
  with:
    template_file: 'R2026b-release-template.json'
    bucket: 'my-release-bucket'
    key: 'R2026b/aws-matlab-template.json'
```

### Tests
The unit tests run on every pull request that changes the action (`test-publish-release-template.yml`). To run them locally, from `.github/actions/publish-release-template`: `pip install -r tests/requirements.txt`, then `pytest tests/test_*.py`. S3 is mocked with moto.

----

Copyright 2026 The MathWorks, Inc.

----

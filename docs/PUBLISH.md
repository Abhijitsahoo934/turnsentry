# Publishing TurnSentry 0.7.1

The GitHub release and the Python registries are independent. Pull requests build and check the package without requesting an identity token. Only a manual dispatch from main with a matching confirmation can start the isolated upload job. A skipped upload does not establish publication.

1. Review the changes and CI results, then merge the intended revision. Set up separate GitHub environments testpypi and pypi restricted to main. Require a reviewer where available.
2. Use the account you want to own the project. Configure a pending GitHub publisher in [TestPyPI](https://test.pypi.org/manage/account/publishing/) first. For an existing project use its publishing settings. The project name is turnsentry, owner Abhijitsahoo934, repository turnsentry, workflow publish.yml and environment testpypi. No long-lived API token is needed.
3. From Actions choose Build and verify Python distributions. Dispatch on main with destination testpypi and confirmation "testpypi 0.7.1" without quotes. Check the publish job, the package page and the exact commit. Install in a clean virtual environment with the following commands.

       python -m pip install --index-url https://test.pypi.org/simple/ --no-deps turnsentry==0.7.1
       python -m turnsentry --version
       python -m turnsentry pilot test-run

4. After the owner approves publication, repeat the publisher setup at [PyPI](https://pypi.org/manage/account/publishing/) with environment pypi. Ensure main is unchanged since the test. Dispatch with destination pypi and confirmation "pypi 0.7.1" without quotes. Verify on a fresh machine with python -m pip install --no-deps turnsentry==0.7.1. Each dispatch rebuilds the distribution. Verify digests against that dispatch's logs.
5. Keep the two version confirmations synchronized with the version in pyproject.toml. Never assume a project name is reserved. If a version is already present, investigate rather than retrying with different files.

[PyPI trusted publishing documentation](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)

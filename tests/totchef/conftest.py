(
    """Fixtures for the prose-style tests, by role (arrange/act/assert); only system boundaries """
    """(bash, network, `$HOME`, host) are mocked."""
)

from act_fixtures import chef, cli, totchef
from arrange_fixtures import (
    bundled_files,
    chezmoi_cook,
    chezmoi_provisioned,
    chezmoi_repo,
    color_output,
    custom_cooks,
    git_needs_install,
    home,
    http,
    installed_totchef_skill,
    isolated_host,
    recipe,
    register_plugin,
    scenario,
    system,
    terminal,
    totchef_version,
    zyp_skills,
)
from assert_fixtures import read_json
from container_fixtures import apply_in_container, container_image, run_in_container

__all__ = [
    "apply_in_container",
    "bundled_files",
    "chef",
    "chezmoi_cook",
    "chezmoi_provisioned",
    "chezmoi_repo",
    "cli",
    "color_output",
    "container_image",
    "custom_cooks",
    "git_needs_install",
    "home",
    "http",
    "installed_totchef_skill",
    "isolated_host",
    "read_json",
    "recipe",
    "register_plugin",
    "run_in_container",
    "scenario",
    "system",
    "terminal",
    "totchef",
    "totchef_version",
    "zyp_skills",
]

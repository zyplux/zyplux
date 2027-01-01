"""totchef — declarative, idempotent system configuration. Hand it a recipe; it makes the system comply."""

from importlib.metadata import version

from totchef.recipe_types import RecipeConfig, RecipeValue

__all__ = ["RecipeConfig", "RecipeValue", "__version__"]

__version__ = version("totchef")

"""Mark wheels containing a native Fortran executable as platform-specific."""

from setuptools import Distribution, setup
from setuptools.command.bdist_wheel import bdist_wheel


class DesktopDistribution(Distribution):
    def has_ext_modules(self):
        # The wheel carries a native executable, so install it in platlib.
        return True


class DesktopWheel(bdist_wheel):
    def get_tag(self):
        _, _, platform = super().get_tag()
        return "py3", "none", platform


setup(distclass=DesktopDistribution, cmdclass={"bdist_wheel": DesktopWheel})

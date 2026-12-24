"""The fence of conftest.py is there: nothing of a test shows on the person's screen or touches their keychain."""

from ech0_plugin.testing import assert_desktop_fenced


def test_the_fence_is_there():
    assert_desktop_fenced()

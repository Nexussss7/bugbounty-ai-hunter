from nighthawk.config import SafetyConfig
from nighthawk.safety import SafetyGate, SafetyError, NeedsHumanConfirmation
import pytest


def _cfg():
    return SafetyConfig(
        require_authorization_file=True,
        destructive_actions_require_human=True,
        max_password_attempts=10,
        hard_blocklist=["rm -rf /", "mkfs.", "shutdown"],
        soft_blocklist=["hydra", "metasploit"],
    )


def test_hard_blocklist_blocks():
    g = SafetyGate(cfg=_cfg())
    with pytest.raises(SafetyError):
        g.check("rm -rf /")


def test_soft_blocklist_requires_confirmation():
    g = SafetyGate(cfg=_cfg(), yolo=False)
    with pytest.raises(NeedsHumanConfirmation):
        g.check("hydra -l root -P rockyou.txt ssh://10.0.0.1")


def test_yolo_allows_soft():
    g = SafetyGate(cfg=_cfg(), yolo=True)
    g.check("hydra -l root -P rockyou.txt ssh://10.0.0.1")


def test_password_attempts_cap():
    g = SafetyGate(cfg=_cfg(), yolo=True)
    with pytest.raises(SafetyError):
        g.check("hydra -l root -P rockyou.txt -t 99 ssh://10.0.0.1")

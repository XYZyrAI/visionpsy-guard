"""Pure-pixel local VisionPsy2-850M Computer Use agent package.

Anti-cheat contract:
- Consumes ONLY raw viewport PNG bytes and a natural-language task goal string.
- Produces pixel actions (`click(x_px, y_px)`), `stop(reason)`, or `done(summary)`.
- Zero imports of `playwright`, `mock_app`, or `verifier`; zero DOM/selector/URL
  inspection; zero hardcoded target coordinates; zero scenario branching.
"""

from agent.client import VisionPsyClient, VisionPsyClientError
from agent.geometry import (
    bbox_center_px,
    compute_zoom_crop_box,
    crop_bbox_to_full_px,
    norm_bbox_to_px,
    parse_bbox_payload,
)
from agent.prompts import TargetSpec, parse_target_from_goal
from agent.vision_agent import (
    AgentConfig,
    AgentRunResult,
    CallTrace,
    PixelBridgeProtocol,
    StepTrace,
    VisionPsyAgent,
)

__all__ = [
    "AgentConfig",
    "AgentRunResult",
    "CallTrace",
    "PixelBridgeProtocol",
    "StepTrace",
    "TargetSpec",
    "VisionPsyAgent",
    "VisionPsyClient",
    "VisionPsyClientError",
    "bbox_center_px",
    "compute_zoom_crop_box",
    "crop_bbox_to_full_px",
    "norm_bbox_to_px",
    "parse_bbox_payload",
    "parse_target_from_goal",
]


"""
FieldProof inspection requirements catalogue.

These are example visual inspection requirements.
They are not a substitute for official engineering
standards or a professional safety inspection.
"""

INSPECTION_REQUIREMENTS = [
    {
        "requirement_id": "SOLAR-REQ-001",
        "inspection_type": "solar_panel_visual_inspection",
        "title": "Solar panel surface condition",
        "description": (
            "Document the visible condition of solar panel "
            "surfaces and identify obvious physical damage."
        ),
        "acceptable_evidence": [
            "clear_panel_photo",
            "close_up_photo"
        ],
        "verification_guidance": (
            "Look for clearly visible cracks, broken glass, "
            "surface damage, dirt or other abnormalities. "
            "Do not claim that micro-cracks are absent "
            "from an ordinary photograph."
        )
    },
    {
        "requirement_id": "SOLAR-REQ-002",
        "inspection_type": "solar_panel_visual_inspection",
        "title": "Vegetation and shading",
        "description": (
            "Document vegetation or other visible objects "
            "that may obstruct or shade solar panels."
        ),
        "acceptable_evidence": [
            "site_overview_photo",
            "panel_array_photo"
        ],
        "verification_guidance": (
            "Identify visible vegetation and potential "
            "shading. If the image does not establish "
            "whether the active panel area is shaded, "
            "mark the result unclear."
        )
    },
    {
        "requirement_id": "SOLAR-REQ-003",
        "inspection_type": "solar_panel_visual_inspection",
        "title": "Mounting structure condition",
        "description": (
            "Document visible solar panel mounting "
            "structures and their apparent physical condition."
        ),
        "acceptable_evidence": [
            "mounting_structure_photo",
            "site_overview_photo"
        ],
        "verification_guidance": (
            "Look for visible bending, corrosion or "
            "obvious physical damage. A distant photograph "
            "cannot verify bolt tightness or structural safety."
        )
    },
    {
        "requirement_id": "SOLAR-REQ-004",
        "inspection_type": "solar_panel_visual_inspection",
        "title": "Electrical connection documentation",
        "description": (
            "Provide suitable evidence documenting relevant "
            "electrical connections and wiring."
        ),
        "acceptable_evidence": [
            "electrical_connection_photo",
            "maintenance_report"
        ],
        "verification_guidance": (
            "Check whether relevant connections are "
            "documented and visibly identifiable. "
            "A photograph alone cannot confirm electrical "
            "functionality, grounding or circuit safety."
        )
    },
    {
        "requirement_id": "SOLAR-REQ-005",
        "inspection_type": "solar_panel_visual_inspection",
        "title": "Inspection site coverage",
        "description": (
            "Provide an overview photograph that documents "
            "the inspected solar panel installation."
        ),
        "acceptable_evidence": [
            "site_overview_photo"
        ],
        "verification_guidance": (
            "Check whether the image provides a sufficiently "
            "clear overview of the relevant installation. "
            "Do not assume that one photograph documents "
            "every panel or component."
        )
    }
]


def get_inspection_requirements(
    inspection_type: str = "solar_panel_visual_inspection"
) -> list[dict]:
    """
    Return requirements for the requested inspection type.
    """

    return [
        requirement.copy()
        for requirement in INSPECTION_REQUIREMENTS
        if requirement["inspection_type"] == inspection_type
    ]

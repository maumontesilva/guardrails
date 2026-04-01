"""Stub patent data for the MCP server.

No real patent database or LLM is used. Results are filtered by naive
keyword matching against title and abstract fields.
"""

STUB_PATENTS: list[dict] = [
    {
        "patent_id": "US10000001B2",
        "title": "System and method for distributed computing using neural networks",
        "abstract": (
            "A distributed computing system comprising a plurality of processing nodes "
            "interconnected via a high-speed network fabric. Each node executes a portion "
            "of a neural network inference task, enabling horizontal scaling of deep learning "
            "workloads without centralised coordination."
        ),
        "assignee": "Distributed AI Corp",
        "filing_date": "2020-01-15",
    },
    {
        "patent_id": "US10000002B2",
        "title": "Solar panel efficiency optimisation using adaptive tracking",
        "abstract": (
            "A photovoltaic panel assembly with motorised single-axis tracking and an embedded "
            "controller that maximises energy yield by computing the optimal tilt angle in "
            "real time from irradiance sensors and weather forecast data."
        ),
        "assignee": "SolarTech Innovations",
        "filing_date": "2019-06-20",
    },
    {
        "patent_id": "US10000003B2",
        "title": "Quantum computing error correction using surface codes",
        "abstract": (
            "A method for implementing surface code error correction on a superconducting "
            "quantum processor. The method reduces logical qubit error rates below the "
            "fault-tolerance threshold by performing syndrome measurements every 100 ns."
        ),
        "assignee": "Quantum Research Labs",
        "filing_date": "2021-03-08",
    },
    {
        "patent_id": "US10000004B2",
        "title": "Biodegradable polymer composite for medical implants",
        "abstract": (
            "A biodegradable polymer composite comprising poly-lactic acid and hydroxyapatite "
            "nanoparticles suitable for load-bearing orthopaedic implants. The composite "
            "degrades at a controlled rate matching bone ingrowth kinetics."
        ),
        "assignee": "BioMed Materials Inc",
        "filing_date": "2018-11-30",
    },
    {
        "patent_id": "US10000005B2",
        "title": "Autonomous vehicle lane-change decision system",
        "abstract": (
            "A real-time decision system for autonomous vehicles that evaluates lane-change "
            "safety using a multi-agent reinforcement learning model trained on highway driving "
            "data. The system outputs a risk score and executes manoeuvres below a configurable "
            "threshold."
        ),
        "assignee": "AutoDrive Technologies",
        "filing_date": "2020-09-14",
    },
    {
        "patent_id": "US10000006B2",
        "title": "Secure multi-party computation protocol for federated learning",
        "abstract": (
            "A cryptographic protocol enabling multiple organisations to jointly train a machine "
            "learning model without sharing raw training data. The protocol uses homomorphic "
            "encryption to aggregate gradients while preserving data privacy."
        ),
        "assignee": "Privacy Computing Corp",
        "filing_date": "2022-02-01",
    },
    {
        "patent_id": "US10000007B2",
        "title": "Carbon capture membrane with enhanced CO2 selectivity",
        "abstract": (
            "A polymer membrane incorporating metal-organic framework fillers that achieves "
            "CO2/N2 selectivity above 50 at ambient temperature. The membrane is suitable "
            "for post-combustion carbon capture from power plant flue gas streams."
        ),
        "assignee": "CleanAir Technologies",
        "filing_date": "2021-07-19",
    },
    {
        "patent_id": "US10000008B2",
        "title": "Natural language processing pipeline for patent claim analysis",
        "abstract": (
            "A transformer-based NLP pipeline that parses patent claims into structured "
            "semantic graphs, enabling automated prior art searches and claim scope "
            "assessment. The system achieves 94% F1 on the PatentClaim benchmark dataset."
        ),
        "assignee": "IP Analytics Ltd",
        "filing_date": "2022-05-12",
    },
    {
        "patent_id": "US10000009B2",
        "title": "Lithium-sulphur battery with polysulphide shuttle suppression",
        "abstract": (
            "A lithium-sulphur battery cell design incorporating a graphene oxide interlayer "
            "that physically blocks polysulphide migration to the anode, extending cycle life "
            "to over 1000 charge-discharge cycles at C/2 rate."
        ),
        "assignee": "NextGen Energy Storage",
        "filing_date": "2020-12-03",
    },
    {
        "patent_id": "US10000010B2",
        "title": "Edge computing framework for IoT sensor data processing",
        "abstract": (
            "A lightweight edge computing framework that deploys containerised data processing "
            "pipelines to resource-constrained IoT gateway devices. The framework supports "
            "over-the-air model updates and local inference without cloud connectivity."
        ),
        "assignee": "EdgeCloud Systems",
        "filing_date": "2021-10-27",
    },
    {
        "patent_id": "US10000011B2",
        "title": "CRISPR-based gene editing delivery using lipid nanoparticles",
        "abstract": (
            "A lipid nanoparticle formulation optimised for in vivo delivery of CRISPR-Cas9 "
            "ribonucleoprotein complexes to hepatocytes. The formulation achieves greater than "
            "80% editing efficiency in murine liver models with minimal off-target effects."
        ),
        "assignee": "GenEdit Therapeutics",
        "filing_date": "2023-01-09",
    },
    {
        "patent_id": "US10000012B2",
        "title": "Antenna array beamforming for 5G millimetre wave base stations",
        "abstract": (
            "A hybrid analogue-digital beamforming architecture for 5G mmWave base stations "
            "that reduces the number of required RF chains by 75% while maintaining spectral "
            "efficiency within 3 dB of fully digital beamforming."
        ),
        "assignee": "WirelessNext Corp",
        "filing_date": "2019-04-22",
    },
]


def generate_stub_results(query: str, max_results: int) -> list[dict]:
    """Return up to max_results stub patents matching the query.

    Matching is case-insensitive keyword search across title and abstract.
    Falls back to returning the first max_results patents when nothing matches.
    """
    words = [w.lower() for w in query.split() if len(w) > 2]
    if not words:
        return STUB_PATENTS[:max_results]

    scored: list[tuple[int, dict]] = []
    for patent in STUB_PATENTS:
        text = (patent["title"] + " " + patent["abstract"]).lower()
        score = sum(1 for w in words if w in text)
        if score > 0:
            scored.append((score, patent))

    scored.sort(key=lambda x: x[0], reverse=True)
    matched = [p for _, p in scored[:max_results]]

    if not matched:
        return STUB_PATENTS[:max_results]

    return matched

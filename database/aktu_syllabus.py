"""Verified AKTU 2026-27 CSE-stream first-semester catalog data."""

from typing import Any


OFFICIAL_SYLLABUS_URL = (
    "https://fms.aktu.ac.in/Resources/aktu/pdf/syllabus/Syllabus2627/"
    "CSE_Stream_AKTU_UG_B_Tech__Course_Structure_Syllabus_Evaluation_Scheme_Hyperlinked.pdf"
)

PROFILE = {
    "university": "Dr. A.P.J. Abdul Kalam Technical University",
    "college": "Galgotias College of Engineering and Technology",
    "branch": "Computer Science and Engineering (Artificial Intelligence & Machine Learning)",
    "academic_session": "2026-27",
    "semester": 1,
    "stream": "CSE Stream",
    "source_url": OFFICIAL_SYLLABUS_URL,
}


def _topic(name: str, description: str | None = None) -> dict[str, str]:
    return {"name": name, "description": description or name}


def _unit(
    number: int,
    title: str,
    topics: list[dict[str, str]],
    *,
    kind: str = "Unit",
    weightage: int | None = None,
    hours: int | None = None,
    mcq: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "number": number,
        "kind": kind,
        "title": title,
        "weightage": weightage,
        "hours": hours,
        "topics": topics,
        "mcq": mcq,
    }


def _mcq(
    question: str,
    options: list[str],
    correct: str,
    explanation: str,
    difficulty: str,
) -> dict[str, Any]:
    return {
        "question": question,
        "options": options,
        "correct": correct,
        "explanation": explanation,
        "difficulty": difficulty,
    }


def _course(
    code: str,
    name: str,
    category: str,
    credits: int | None,
    choice_group: str,
    choice_label: str,
    course_type: str,
    scheme_row: int,
    pdf_pages: str,
    units: list[dict[str, Any]],
    *,
    l: int = 0,
    t: int = 0,
    p: int = 0,
    ncrf_hours: int = 0,
    scheme_category: str | None = None,
    syllabus_note: str | None = None,
) -> dict[str, Any]:
    return {
        "code": code,
        "name": name,
        "category": category,
        "scheme_category": scheme_category or category,
        "credits": credits,
        "choice_group": choice_group,
        "choice_label": choice_label,
        "course_type": course_type,
        "scheme_row": scheme_row,
        "pdf_pages": pdf_pages,
        "l": l,
        "t": t,
        "p": p,
        "ncrf_hours": ncrf_hours,
        "syllabus_note": syllabus_note,
        "units": units,
    }


COURSES: list[dict[str, Any]] = [
    _course(
        "AAS101E",
        "Quantum Physics and Applications",
        "BSC",
        3,
        "science-theory",
        "Science theory option: Quantum Physics and Applications OR Applied Chemistry for Smart Systems",
        "Theory",
        1,
        "7-9",
        [
            _unit(1, "Fundamentals of Quantum Mechanics", [
                _topic("Classical mechanics limitations and matter waves", "Inadequacy of classical mechanics; de Broglie matter waves; Davisson-Germer experiment."),
                _topic("Wave packets and velocities", "Wave packet, phase velocity and group velocity."),
                _topic("Uncertainty and Schrödinger equations", "Heisenberg uncertainty principle and applications; time-dependent and time-independent Schrödinger wave equations."),
                _topic("Particle in a one-dimensional box", "Particle confined in a one-dimensional box; wave function and its physical interpretation."),
            ], weightage=20, mcq=_mcq(
                "If a particle's momentum doubles, what happens to its de Broglie wavelength?",
                ["It doubles", "It halves", "It stays the same", "It becomes zero"],
                "B", "The de Broglie relation is λ = h/p, so doubling momentum halves wavelength.", "Easy",
            )),
            _unit(2, "Quantum Theory of Solids", [
                _topic("Free-electron theory and Fermi-Dirac distribution"),
                _topic("Energy bands and band gap", "Energy bands in solids and band gap."),
                _topic("Conductors, semiconductors and insulators"),
                _topic("Semiconductor properties", "Effective mass, density of states, intrinsic and extrinsic semiconductors, conductivity and Fermi level."),
            ], weightage=20, mcq=_mcq(
                "What is the usual effect of adding a pentavalent donor impurity such as phosphorus to silicon?",
                ["It creates an n-type semiconductor", "It creates a p-type semiconductor", "It removes all charge carriers", "It makes silicon an insulator"],
                "A", "A donor contributes extra electrons, making electrons the majority carriers in n-type silicon.", "Medium",
            )),
            _unit(3, "Quantum Computing and Communication", [
                _topic("Quantum computation, states and qubits"),
                _topic("Superposition, entanglement and decoherence"),
                _topic("Physical realization of qubits", "Solid-state and photonic qubits."),
                _topic("Quantum gates and cryptography", "Single- and multi-qubit gates; quantum cryptography and quantum key distribution (QKD)."),
            ], weightage=20, mcq=_mcq(
                "A normalized qubit is (√3/2)|0⟩ + (1/2)|1⟩. What is the probability of measuring |1⟩?",
                ["1/4", "1/2", "3/4", "1"],
                "A", "The measurement probability is the squared magnitude of the |1⟩ amplitude: |1/2|² = 1/4.", "Hard",
            )),
            _unit(4, "Photonics", [
                _topic("Optical fibers", "Acceptance angle and cone, numerical aperture, light propagation, attenuation and attenuation coefficient."),
                _topic("Laser interaction with matter", "Absorption, spontaneous emission and stimulated emission; Einstein coefficients."),
                _topic("Laser operation and applications", "Ruby and He-Ne lasers; principle of operation and applications."),
            ], weightage=20, mcq=_mcq(
                "Which principle guides light along an optical fiber?",
                ["Diffraction", "Total internal reflection", "Photoelectric effect", "Magnetic induction"],
                "B", "Light is guided by repeated total internal reflection at the core-cladding boundary when the required conditions are met.", "Easy",
            )),
            _unit(5, "Superconductors and Nanomaterials", [
                _topic("Superconducting behavior", "Temperature dependence of resistivity and critical field; Meissner effect; Type I and Type II materials; persistent current and high-temperature superconductors."),
                _topic("Superconductor properties and applications"),
                _topic("Nanomaterial properties and applications"),
                _topic("Quantum-confined nanostructures", "Quantum dots, quantum wires and quantum wells."),
            ], weightage=20, mcq=_mcq(
                "What is the Meissner effect?",
                ["A superconductor expels magnetic flux below its critical temperature", "A wire's resistance increases without limit", "A laser emits coherent light", "A semiconductor changes from n-type to p-type"],
                "A", "Magnetic-field expulsion below the transition temperature is a defining superconducting property.", "Medium",
            )),
        ],
        l=3, ncrf_hours=45,
    ),
    _course(
        "AAS102D",
        "Applied Chemistry for Smart Systems",
        "BSC",
        3,
        "science-theory",
        "Science theory option: Quantum Physics and Applications OR Applied Chemistry for Smart Systems",
        "Theory",
        1,
        "10-12",
        [
            _unit(1, "Chemistry of Hardware Materials", [
                _topic("Computing and electronic materials", "Materials used in computers and electronic devices; conductors and semiconductors."),
                _topic("Silicon and doping", "Silicon properties and basic doping concepts."),
                _topic("PCB materials and soldering materials"),
                _topic("Insulators, dielectrics and reliability", "Insulating/dielectric materials; reliability and corrosion of electronic components."),
            ], weightage=20, mcq=_mcq(
                "Why is a dielectric substrate used in a printed circuit board?",
                ["To electrically isolate conductive tracks", "To store program instructions", "To generate a clock signal", "To make every track superconducting"],
                "A", "The insulating substrate prevents unintended electrical paths between conductive traces.", "Easy",
            )),
            _unit(2, "Energy Storage and Power Chemistry", [
                _topic("Electrochemistry fundamentals"),
                _topic("Primary and secondary batteries"),
                _topic("Lithium-ion batteries", "Applications in laptops, mobile devices and EVs; battery safety and charging principles."),
                _topic("Other energy-storage systems", "Supercapacitors, fuel cells, energy-harvesting materials and wireless charging."),
            ], weightage=20, mcq=_mcq(
                "During charging of a typical lithium-ion cell, lithium ions move through the electrolyte from:",
                ["Anode to cathode", "Cathode to anode", "Separator to casing", "External circuit to electrolyte"],
                "B", "During charging, lithium ions move from cathode to anode; electrons travel through the external charging circuit.", "Medium",
            )),
            _unit(3, "Sensors and Chemical Detection", [
                _topic("Chemical sensing principles and electrochemical sensors", "Amperometric and potentiometric sensors."),
                _topic("Gas sensors", "Metal-oxide, optical and MEMS-based sensors."),
                _topic("Biosensors", "Enzyme, immunosensor and DNA sensors."),
                _topic("Detection systems", "RFID tag chemistry; environmental monitoring; electronic-nose technology."),
            ], weightage=20, mcq=_mcq(
                "What electrical quantity does an amperometric sensor primarily measure at an applied potential?",
                ["Current", "Resistance only", "Magnetic flux", "Optical wavelength"],
                "A", "An amperometric sensor measures current associated with an electrochemical reaction; current can vary with analyte concentration.", "Medium",
            )),
            _unit(4, "Nanomaterials and Functional Materials", [
                _topic("Nanotechnology and nanomaterials", "Carbon nanotubes, graphene and quantum dots."),
                _topic("Smart coatings", "Self-cleaning and hydrophobic surfaces."),
                _topic("Responsive materials", "Photochromic and thermochromic materials; shape-memory polymers."),
                _topic("Smart-system applications", "Flexible electronics and smart devices."),
            ], weightage=20, mcq=_mcq(
                "What explains the size-dependent optical response of quantum dots?",
                ["Quantum confinement changes their allowed energy levels", "All dots have identical bulk energy bands", "Their output depends only on battery voltage", "They contain no charge carriers"],
                "A", "At nanoscale dimensions, confinement makes energy levels and optical properties dependent on particle size.", "Hard",
            )),
            _unit(5, "Green Chemistry and E-waste Management", [
                _topic("Green chemistry principles and environmentally friendly electronic materials"),
                _topic("Biodegradable electronics and e-waste hazards"),
                _topic("Recycling and recovery", "Recycling electronic waste and recovery of valuable metals."),
                _topic("Sustainable manufacturing", "RoHS and WEEE directives; circular economy in electronics."),
            ], weightage=20, mcq=_mcq(
                "Which action best supports circular electronics manufacturing?",
                ["Recover valuable materials from discarded electronics", "Mix electronic waste with food waste", "Burn circuit boards in the open", "Discard batteries in ordinary soil"],
                "A", "Appropriate recycling recovers materials and reduces hazardous waste and resource loss.", "Easy",
            )),
        ],
        l=3, ncrf_hours=45,
    ),
    _course(
        "AAS103D",
        "Calculus and Linear Algebra",
        "BSC",
        4,
        "core-mathematics",
        "Core Semester I course",
        "Theory",
        2,
        "13-16",
        [
            _unit(1, "Calculus of Several Variables", [
                _topic("Limits, continuity and differentiability", "For functions of two variables."),
                _topic("Partial, composite and total derivatives"),
                _topic("Euler's theorem and changes of variables", "Homogeneous functions; expansion for functions of two variables."),
                _topic("Jacobians", "Jacobian properties (without proof)."),
                _topic("Optimization and errors", "Maxima/minima of several-variable functions; Lagrange multipliers; approximation of errors."),
            ], weightage=20, mcq=_mcq(
                "For f(x,y)=x²y+3y, what is ∂f/∂x at (1,2)?",
                ["2", "4", "5", "7"],
                "B", "Treat y as constant: ∂f/∂x=2xy. At (1,2), this equals 4.", "Easy",
            )),
            _unit(2, "Multiple Integrals", [
                _topic("Double and triple integral evaluation"),
                _topic("Changing order and variables", "Change of order of integration and change of variables in double integrals."),
                _topic("Beta and Gamma functions", "Definitions and properties of Beta and Gamma functions."),
                _topic("Dirichlet integral"),
                _topic("Geometric applications", "Area and volume using double and triple integrals; data-density and probability-distribution applications."),
            ], weightage=20, mcq=_mcq(
                "Evaluate ∫₀¹ ∫₀ˣ 2y dy dx.",
                ["1/3", "1/2", "1", "2"],
                "A", "The inner integral is x²; integrating x² from 0 to 1 gives 1/3.", "Medium",
            )),
            _unit(3, "Vector Calculus", [
                _topic("Scalar and vector point functions"),
                _topic("Gradient and directional derivatives"),
                _topic("Divergence and curl", "Applications to solenoidal and irrotational vector fields."),
                _topic("Vector integration"),
                _topic("Integral theorems", "Stokes theorem and Gauss divergence theorem (without proof)."),
            ], weightage=20, mcq=_mcq(
                "For F=(x²,y²,z²), what is ∇·F at (1,1,1)?",
                ["2", "3", "6", "9"],
                "C", "The divergence is 2x+2y+2z, which equals 6 at the given point.", "Medium",
            )),
            _unit(4, "Matrices", [
                _topic("Complex matrices", "Hermitian, skew-Hermitian and unitary matrices."),
                _topic("Elementary transformations, inverse and rank", "Inverse by E-transformations; rank by echelon form."),
                _topic("Linear systems", "Direct Gauss elimination and iterative Gauss-Seidel methods."),
                _topic("Eigenvalues, eigenvectors and diagonalization", "Similarity transformation and stability interpretation."),
                _topic("Computational applications", "Error-correction codes, graphics, circuit analysis and PCA."),
            ], weightage=20, mcq=_mcq(
                "What are the eigenvalues of [[4,1],[2,3]]?",
                ["1 and 6", "3 and 4", "2 and 5", "2 and 3"],
                "C", "The characteristic polynomial is (4−λ)(3−λ)−2 = λ²−7λ+10 = (λ−5)(λ−2).", "Hard",
            )),
            _unit(5, "Introduction to Vector Spaces", [
                _topic("Fields and vector spaces"),
                _topic("Basic properties and subspaces"),
                _topic("Linear dependence and independence"),
                _topic("Basis and dimension"),
                _topic("Engineering applications", "Data modelling/compression, signal representation and noise reduction."),
            ], weightage=20, mcq=_mcq(
                "Which statement is true of (1,0), (0,1), and (1,1) in R²?",
                ["They are independent", "They form a basis", "They span R³", "They are dependent"],
                "D", "The third vector is the sum of the first two, so the set is linearly dependent.", "Easy",
            )),
        ],
        l=3, t=1, ncrf_hours=60,
    ),
    _course(
        "AEE101A",
        "Fundamentals of Electrical Engineering",
        "ESC",
        3,
        "electrical-theory",
        "Engineering theory option: Electrical Engineering OR Electronics Engineering",
        "Theory",
        3,
        "21-23",
        [
            _unit(1, "Basic Electrical Quantities and DC Circuits", [
                _topic("Charge, current, voltage, EMF and resistance; Ohm's law"),
                _topic("Series/parallel resistors and dividers", "Voltage-divider and current-divider rules."),
                _topic("DC power and energy"),
                _topic("Kirchhoff laws and circuit analysis", "KVL, KCL, simple mesh/nodal analysis and Thevenin's theorem."),
            ], weightage=20, mcq=_mcq(
                "A 4 Ω and an 8 Ω resistor are in series across 12 V. What current flows?",
                ["0.5 A", "1 A", "2 A", "3 A"],
                "B", "The total resistance is 12 Ω, so I=V/R=12/12=1 A.", "Easy",
            )),
            _unit(2, "AC Circuits", [
                _topic("AC generation and sinusoidal values", "Peak, RMS, average and form factor."),
                _topic("Phasors and pure R, L and C circuits"),
                _topic("Series RL/RC circuits and impedance"),
                _topic("Power and power factor", "Active, reactive and apparent power; power-factor improvement and wattmeter measurement."),
            ], weightage=20, mcq=_mcq(
                "A pure 50 Ω resistor is connected to 100 V RMS AC. What is its average power?",
                ["2 W", "50 W", "200 W", "5,000 W"],
                "C", "For a pure resistor, P=V²/R=100²/50=200 W.", "Medium",
            )),
            _unit(3, "Three-Phase Systems", [
                _topic("Advantages and generation of balanced three-phase supply"),
                _topic("Star and delta connections", "Phase and line voltages and currents."),
                _topic("Balanced three-phase power and two-wattmeter method"),
                _topic("Neutral-wire concept"),
            ], weightage=20, mcq=_mcq(
                "A balanced star-connected system has a phase voltage of 230 V. What is the approximate line voltage?",
                ["133 V", "230 V", "398 V", "690 V"],
                "C", "For a star connection, VL=√3 Vph, approximately 1.732×230=398 V.", "Hard",
            )),
            _unit(4, "Magnetic Circuits and Transformers", [
                _topic("Magnetic flux, flux density, MMF and reluctance"),
                _topic("Series magnetic circuits and Faraday's law"),
                _topic("Self and mutual inductance"),
                _topic("Single-phase transformer", "Operation, EMF equation, turns/voltage/current ratios, equivalent circuit, losses and efficiency."),
            ], weightage=20, mcq=_mcq(
                "An ideal transformer has 1,000 primary turns and 100 secondary turns. With 230 V on the primary, what is the secondary voltage?",
                ["2.3 V", "23 V", "230 V", "2,300 V"],
                "B", "Vs/Vp=Ns/Np=100/1000=0.1, so Vs=23 V.", "Easy",
            )),
            _unit(5, "Electrical Machines and Emerging Electrical Systems", [
                _topic("DC motors", "Principle, back EMF, torque, speed control, types and applications."),
                _topic("BLDC motors and applications"),
                _topic("Three-phase induction motors", "Rotating magnetic field, slip, torque and applications."),
                _topic("Solar photovoltaic systems", "Single-diode model and I-V/P-V characteristics."),
                _topic("Electrical laboratory safety"),
            ], weightage=20, mcq=_mcq(
                "What replaces mechanical brushes for commutation in a BLDC motor?",
                ["Electronic switching", "Carbon brushes and a commutator", "A transformer core", "A fuse"],
                "A", "BLDC motors use electronic commutation rather than brushes and a mechanical commutator.", "Medium",
            )),
        ],
        l=2, t=1, ncrf_hours=45,
    ),
    _course(
        "AEC101A",
        "Fundamentals of Electronics Engineering",
        "ESC",
        3,
        "electrical-theory",
        "Engineering theory option: Electrical Engineering OR Electronics Engineering",
        "Theory",
        3,
        "24-27",
        [
            _unit(1, "Diodes and Power-Supply Circuits", [
                _topic("PN-junction depletion region and biasing"),
                _topic("Ideal/real diode and V-I characteristics; diode switching"),
                _topic("Half-wave and full-wave bridge rectifiers; filter capacitor"),
                _topic("Zener regulator and LED", "Zener breakdown, voltage regulation, LED operation and current limiting."),
            ], weightage=20, mcq=_mcq(
                "What is the main result of a full-wave bridge rectifier?",
                ["Both AC half-cycles produce the same load-current direction", "AC frequency becomes zero", "Output becomes a perfect sine wave", "The circuit stores digital data"],
                "A", "The bridge routes each half-cycle so the load polarity remains the same; filtering is needed to smooth the pulsating output.", "Easy",
            )),
            _unit(2, "Transistors as Switches and Amplifiers", [
                _topic("BJT construction and V-I characteristics; NPN and PNP"),
                _topic("Cutoff, active and saturation regions"),
                _topic("BJT switching and common-emitter amplifier"),
                _topic("FET and MOSFET", "N-channel MOSFET, gate-source voltage and switching; digital/power-electronics use."),
            ], weightage=20, mcq=_mcq(
                "In a simple NPN transistor switch, which operating region corresponds to the ON state?",
                ["Cutoff", "Saturation", "Breakdown", "Reverse-active only"],
                "B", "With sufficient base drive the transistor saturates and conducts; cutoff is the OFF state.", "Medium",
            )),
            _unit(3, "Operational Amplifiers", [
                _topic("Ideal and practical op-amp characteristics", "Ideal characteristics and practical 741 IC."),
                _topic("Inverting and non-inverting amplifiers", "Voltage-gain formulas."),
                _topic("Voltage follower and summing amplifier"),
                _topic("Comparator and signal conditioning", "Threshold detection and sensor, audio and biomedical applications."),
            ], weightage=20, mcq=_mcq(
                "An ideal inverting amplifier has Rf=50 kΩ, Rin=10 kΩ, and Vin=0.2 V. What is the output, assuming it does not saturate?",
                ["+1 V", "−1 V", "+5 V", "−5 V"],
                "B", "The gain is −Rf/Rin=−5, so Vout=−5×0.2=−1 V.", "Medium",
            )),
            _unit(4, "Digital Electronics Basics", [
                _topic("Binary, decimal and hexadecimal conversion"),
                _topic("Logic levels and gates", "AND, OR, NOT, NAND, NOR and XOR truth tables."),
                _topic("Boolean algebra and De Morgan's theorems"),
                _topic("K-maps, half/full adders and multiplexers"),
                _topic("SR and D flip-flops; PLA/PLD concepts"),
            ], weightage=20, mcq=_mcq(
                "Simplify A + A'B.",
                ["A + B", "AB", "A'B", "A' + B'"],
                "A", "A+A'B=(A+A')(A+B)=1(A+B)=A+B.", "Hard",
            )),
            _unit(5, "Electronic Systems and Emerging Applications", [
                _topic("Microcontroller overview and GPIO"),
                _topic("ADC types and PWM concept"),
                _topic("UART, SPI and I2C communication interfaces"),
                _topic("Sensor signal chain", "Sensor → conditioning → ADC → microcontroller."),
                _topic("Wireless links and power management", "Bluetooth, Wi-Fi, Zigbee, LDO and DC-DC converters; IoT, wearable and BMS examples."),
            ], weightage=20, mcq=_mcq(
                "In a sensor system, what does an ADC do before data reaches a microcontroller?",
                ["Converts an analog signal into digital values", "Converts source code into machine code", "Amplifies every signal without limit", "Replaces the sensor"],
                "A", "An ADC samples an analog input and represents it digitally for processing.", "Easy",
            )),
        ],
        l=2, t=1, ncrf_hours=45,
    ),
    _course(
        "ACS101",
        "Programming Languages",
        "ESC",
        3,
        "programming-core",
        "Core Semester I course",
        "Theory",
        4,
        "28-29",
        [
            _unit(1, "C Programming Basics", [
                _topic("C program structure, compilation and execution"),
                _topic("Data types, variables, constants and operators"),
                _topic("C input/output", "scanf and printf."),
                _topic("Type conversion and simple expressions"),
            ], weightage=20, mcq=_mcq(
                "In C, if int value = 9 / 4;, what value is assigned to value?",
                ["2", "2.25", "3", "Compilation error"],
                "A", "Both operands are integers, so integer division discards the fractional part.", "Easy",
            )),
            _unit(2, "C Decision Making and Control Flow", [
                _topic("Control statements"),
                _topic("Loops and loop control", "for, while, do-while, break and continue."),
                _topic("Functions", "Definition, call, return and call by value."),
                _topic("Recursion", "Simple factorial and Fibonacci examples."),
            ], weightage=20, mcq=_mcq(
                "If sum starts at 0, what is its final value after for (i=1; i<=4; i++) sum += i;?",
                ["4", "6", "10", "16"],
                "C", "The loop adds 1+2+3+4, giving 10.", "Medium",
            )),
            _unit(3, "C Advanced Programming Concepts", [
                _topic("One-dimensional arrays", "Declaration, input, output, traversal, and max/min/sum/average."),
                _topic("C strings", "gets/puts as listed in the syllabus; strlen, strcpy and strcmp."),
                _topic("Pointers", "Address and pointer-variable concepts."),
                _topic("Structures"),
                _topic("File handling"),
            ], weightage=20, mcq=_mcq(
                "Given int a[]={3,6,9}; int *p=a;, what does *(p+2) evaluate to?",
                ["3", "6", "9", "An address"],
                "C", "p points to a[0]; advancing by two elements points to a[2], whose value is 9.", "Hard",
            )),
            _unit(4, "Python Introduction", [
                _topic("Python uses and introductory context", "AI, data science, web and automation."),
                _topic("Python variables, data types, print/input and operators"),
                _topic("Python if/else, for and while loops"),
                _topic("Python functions", "def, return and default arguments."),
            ], weightage=20, mcq=_mcq(
                "If score = 40, what is printed by an if score >= 40 branch that prints Pass, with else printing Retry?",
                ["Pass", "Retry", "40", "Nothing"],
                "A", "The condition is true at 40, so the first branch runs.", "Easy",
            )),
            _unit(5, "Python Data Structures and Emerging Applications", [
                _topic("Lists, tuples, dictionaries and sets", "Basic operations only."),
                _topic("File and CSV handling", "Read/write a text file and read a short CSV."),
                _topic("NumPy introduction", "Array, mean and simple arithmetic."),
                _topic("Matplotlib introduction", "Plot a simple line graph."),
                _topic("IoT sensor simulation mini-demo"),
            ], weightage=20, mcq=_mcq(
                "What is len(items) after items=[2,4]; items.append(6)?",
                ["1", "2", "3", "6"],
                "C", "append adds one element, leaving the list with three elements.", "Medium",
            )),
        ],
        l=2, t=1, ncrf_hours=45,
    ),
    _course(
        "AAI101",
        "Introduction to AI and Prompt Engineering",
        "ESC",
        2,
        "ai-mechanical",
        "Course option: Introduction to AI and Prompt Engineering OR Fundamentals of Mechanical Engineering",
        "Theory",
        6,
        "46-49",
        [
            _unit(1, "Introduction to Artificial Intelligence", [
                _topic("AI definition, scope and history", "From Alan Turing to current generative tools."),
                _topic("Types of AI", "Narrow, General and Super AI concepts."),
                _topic("AI, machine learning and deep learning distinctions"),
                _topic("How machines learn", "Data, patterns and predictions; supervised, unsupervised and reinforcement learning."),
                _topic("Data visualization and preprocessing; everyday AI applications"),
            ], weightage=20, mcq=_mcq(
                "Which example is supervised learning?",
                ["Grouping unlabeled photos by similarity", "Learning from examples paired with correct labels", "Choosing actions only from rewards", "Sorting records alphabetically"],
                "B", "Supervised learning uses labeled examples to learn a mapping from inputs to known outputs.", "Easy",
            )),
            _unit(2, "Core AI Concepts", [
                _topic("K-nearest neighbors and Naïve Bayes classification"),
                _topic("K-means clustering"),
                _topic("Classification metrics", "Accuracy, precision, recall, F1 score and MAE as listed."),
                _topic("Neural networks and deep learning", "Neurons, layers, weights, CNNs and GPU motivation."),
                _topic("Computer vision and natural language processing"),
            ], weightage=20, mcq=_mcq(
                "A classifier has 8 true positives and 2 false positives. What is its precision?",
                ["0.2", "0.5", "0.8", "1.0"],
                "C", "Precision = TP/(TP+FP) = 8/(8+2) = 0.8.", "Medium",
            )),
            _unit(3, "Generative AI and Large Language Models", [
                _topic("Generative AI outputs", "Text, images, code, audio and video."),
                _topic("LLMs and training concepts; popular model families"),
                _topic("Tokens, context windows and temperature"),
                _topic("Multimodal AI and image generation"),
                _topic("Limitations and responsible use", "Hallucination, cutoff, bias, academic integrity, plagiarism and disclosure."),
            ], weightage=20, mcq=_mcq(
                "An LLM gives a fluent answer with a citation that cannot be found in the cited source. What is the safest interpretation?",
                ["The answer is reliable because it is fluent", "The citation proves the claim", "It may be a hallucination and should be checked", "The model has updated its training data"],
                "C", "Fluency is not evidence; check the claim and citation against a trustworthy source.", "Medium",
            )),
            _unit(4, "AI Applications Across Engineering Domains", [
                _topic("Civil and mechanical applications", "Structural monitoring, smart cities, traffic, maintenance, design and robotics."),
                _topic("Electrical, electronics and CSE applications", "Smart grids, fault detection, VLSI, code generation, cybersecurity and natural-language interfaces."),
                _topic("Healthcare, biotechnology and agriculture applications"),
                _topic("Chemical and textile applications"),
                _topic("Ethics", "Bias, privacy, displacement and responsible AI."),
            ], weightage=20, mcq=_mcq(
                "Which is an example of AI applied in CSE?",
                ["Code completion based on programming context", "A fixed ruler measuring length", "A resistor limiting current", "A manually sorted list"],
                "A", "Code generation and completion are AI applications in CSE.", "Easy",
            )),
            _unit(5, "Prompt Engineering", [
                _topic("Prompts and prompt quality"),
                _topic("Good prompt principles", "Clarity, context, specificity, role assignment and format instructions."),
                _topic("Prompting techniques", "Zero-shot, few-shot, chain-of-thought and role prompting."),
                _topic("Task-specific prompting", "Summarization, explanation, code, reports, brainstorming and translation."),
                _topic("Domain-specific prompts and engineering tools"),
            ], weightage=20, mcq=_mcq(
                "Which prompt is most likely to produce a useful, constrained technical summary?",
                ["Explain this.", "Write something about AI.", "Summarize it, but be creative.", "Act as a first-year engineering tutor; summarize the supplied passage in five bullets, define technical terms, and use only that passage."],
                "D", "The prompt specifies role, source, format, audience and a factual constraint, reducing ambiguity.", "Hard",
            )),
        ],
        l=2, ncrf_hours=30,
    ),
    _course(
        "AAS104",
        "Introduction to Indian Knowledge System",
        "HSMC",
        2,
        "humanities-theory",
        "Humanities option: Introduction to Indian Knowledge System OR Professional Communication and Technical Writing",
        "Theory",
        5,
        "38-40",
        [
            _unit(1, "Foundations of the Indian Knowledge System", [
                _topic("IKS definition, scope, characteristics and significance; NEP 2020 vision"),
                _topic("Chaturdasha Vidyasthanas", "Four Vedas, four Upavedas and six Vedangas."),
                _topic("Orthodox and heterodox schools of philosophy"),
                _topic("Oral/written knowledge systems and pramanas"),
                _topic("IKS relevance to contemporary engineering"),
            ], weightage=20, mcq=_mcq(
                "In the syllabus context, what does pramana refer to?",
                ["A means of valid knowledge", "A type of semiconductor", "A transformer winding", "A file-compression method"],
                "A", "Pramanas are means or sources by which knowledge is established or validated.", "Easy",
            )),
            _unit(2, "Indian Mathematics, Astronomy and Scientific Thinking", [
                _topic("Decimal place-value system, zero and infinity"),
                _topic("Bhutasankhya and Katapayadi numeration"),
                _topic("Pingala's Chandahshastra and binary representation"),
                _topic("Sulbasutras and contributions of Indian mathematicians"),
                _topic("Indian astronomy and Panchanga"),
            ], weightage=20, mcq=_mcq(
                "Which work is associated in the syllabus with meters and binary representation?",
                ["Arthashastra", "Pingala's Chandahshastra", "Sushruta Samhita", "Panini's Ashtadhyayi"],
                "B", "The syllabus connects Pingala's Chandahshastra with binary representation.", "Medium",
            )),
            _unit(3, "Engineering, Technology and Material Sciences", [
                _topic("Metallurgy", "Wootz steel, zinc distillation and the Delhi Iron Pillar."),
                _topic("Town planning and architecture", "Harappan, Vastu and Shilpa Shastra."),
                _topic("Water management", "Stepwells, tanks and irrigation."),
                _topic("Textile engineering and materials-science case studies"),
            ], weightage=20, mcq=_mcq(
                "Which is explicitly listed as an Indian metallurgy example?",
                ["Wootz steel", "Silicon wafer doping", "Lithium-ion charging", "Fiber-optic attenuation"],
                "A", "Wootz steel is named in the engineering, technology and material-sciences unit.", "Easy",
            )),
            _unit(4, "Health, Wellness, Environment and Governance", [
                _topic("Ayurveda", "Charaka, Sushruta and Tridosha."),
                _topic("Yoga and wellness", "Patanjali's Ashtanga."),
                _topic("Environment and sustainability in Indian thought"),
                _topic("Governance and management", "Kautilya's Arthashastra; ethics from the Bhagavad Gita."),
            ], weightage=20, mcq=_mcq(
                "Which Yama is associated with non-harm and respectful communication?",
                ["Ahimsa", "Tapas", "Santosha", "Svadhyaya"],
                "A", "Ahimsa is the principle of non-harm.", "Medium",
            )),
            _unit(5, "Contemporary Relevance, AI and Applications of IKS", [
                _topic("Digital preservation and IPR", "CSIR-TKDL and IKS Division."),
                _topic("Panini's Ashtadhyayi and computational linguistics"),
                _topic("NLP and AI for ancient texts"),
                _topic("IKS-inspired sustainable engineering and innovation"),
            ], weightage=20, mcq=_mcq(
                "A project applies NLP to a Sanskrit text corpus. Which syllabus connection is most direct?",
                ["Panini's Ashtadhyayi and computational linguistics", "Transformer copper losses", "Star-delta motor wiring", "PCB solder corrosion"],
                "A", "The unit connects Panini's grammar, Sanskrit and computational linguistics/AI applications.", "Hard",
            )),
        ],
        l=2, ncrf_hours=30,
    ),
    _course(
        "AAS105",
        "Professional Communication and Technical Writing",
        "HSMC",
        2,
        "humanities-theory",
        "Humanities option: Introduction to Indian Knowledge System OR Professional Communication and Technical Writing",
        "Theory",
        5,
        "41-43",
        [
            _unit(1, "Professional Communication and Workplace Readiness", [
                _topic("Communication process, importance and barriers; 7 Cs"),
                _topic("Business correspondence", "Emails, notices, agendas, minutes, technical reports and proposals."),
                _topic("Résumé, CV and cover-letter writing"),
                _topic("Interviews, networking and digital communication etiquette"),
            ], weightage=20, mcq=_mcq(
                "Which communication principle means that the message should be easy to understand?",
                ["Clarity", "Conciseness only", "Courtesy only", "Completeness only"],
                "A", "Clarity requires understandable, unambiguous wording.", "Easy",
            )),
            _unit(2, "Grammar and Vocabulary for Technical Writing", [
                _topic("Parts of speech and sentence structure"),
                _topic("Common grammatical errors", "Subject-verb agreement, tenses and articles."),
                _topic("Technical vocabulary, word formation and precision"),
                _topic("Tone, style, clarity, editing and proofreading"),
            ], weightage=20, mcq=_mcq(
                "Choose the correct completion: “Each of the draft reports ___ a final review.”",
                ["need", "needs", "needing", "have needed"],
                "B", "Each is singular, so it takes the singular verb needs.", "Medium",
            )),
            _unit(3, "Public Speaking, Presentation and AI-Assisted Communication", [
                _topic("Verbal and non-verbal public-speaking techniques"),
                _topic("Natyashastra communication", "Angika, Vachika and Sattvika Abhinaya."),
                _topic("Presentation planning, delivery, data visualization and slide design"),
                _topic("Elevator pitches and AI-assisted presentation practice"),
                _topic("Ethical use of AI in communication"),
            ], weightage=20, mcq=_mcq(
                "A student uses an AI tool to draft presentation text. What is the most responsible next step?",
                ["Verify factual claims and follow disclosure/citation requirements", "Claim the AI's work as independently verified", "Remove all sources", "Assume fluent text cannot contain errors"],
                "A", "AI-assisted material should be checked and attributed or disclosed as required.", "Medium",
            )),
            _unit(4, "Emotional Intelligence and Critical Thinking", [
                _topic("Emotional intelligence", "Self-awareness, self-regulation, empathy and emotional balance."),
                _topic("Nyaya reasoning, Viveka and judgment"),
                _topic("Value-based decisions and ethical problem-solving"),
                _topic("Reflective thinking in professional contexts"),
            ], weightage=20, mcq=_mcq(
                "A workplace proposal makes a strong claim but supplies little evidence. What best reflects critical thinking?",
                ["Accept it because the presenter is confident", "Check evidence and reasoning, then consider alternatives", "Reject it without reading", "Decide by popularity alone"],
                "B", "Critical thinking examines evidence and inference before reaching a decision.", "Hard",
            )),
            _unit(5, "Leadership, Workplace Well-being and Mindful Communication", [
                _topic("Leadership types and leadership communication"),
                _topic("Active listening, constructive feedback, teamwork and collaboration"),
                _topic("Mental health, stress management and work-life balance"),
                _topic("Yama and Niyama in ethical professional communication"),
                _topic("Panchatantra stories as leadership and conflict-resolution case studies"),
            ], weightage=20, mcq=_mcq(
                "Which response best demonstrates active listening?",
                ["Paraphrase the concern and ask whether you understood it correctly", "Interrupt with an unrelated solution", "Repeat the point louder", "Check messages while the person speaks"],
                "A", "Paraphrasing and checking understanding shows attention and gives the speaker a chance to clarify.", "Easy",
            )),
        ],
        l=2, ncrf_hours=30,
    ),
    _course(
        "AME101A",
        "Fundamentals of Mechanical Engineering",
        "ESC",
        2,
        "ai-mechanical",
        "Course option: Introduction to AI and Prompt Engineering OR Fundamentals of Mechanical Engineering",
        "Theory",
        6,
        "53-56",
        [
            _unit(1, "Engineering Mechanics and Strength of Materials", [
                _topic("Types of forces and their effects"),
                _topic("Stress and strain"),
                _topic("Beam loading", "Point loads and uniformly distributed loads."),
                _topic("Engineering materials", "Metals, polymers, ceramics and composites; properties and uses."),
            ], weightage=20, mcq=_mcq(
                "A 1,000 N force acts uniformly on an area of 0.01 m². What is the normal stress?",
                ["1 kPa", "10 kPa", "100 kPa", "1 MPa"],
                "C", "Stress = F/A = 1000/0.01 = 100,000 Pa = 100 kPa.", "Easy",
            )),
            _unit(2, "Thermodynamics and Heat Transfer Basics", [
                _topic("Thermodynamic systems and surroundings"),
                _topic("Laws of thermodynamics"),
                _topic("Conduction, convection and radiation"),
                _topic("Computing applications", "Processor heat sinks, server-room cooling and EV battery thermal management."),
            ], weightage=20, mcq=_mcq(
                "Heat moves from a processor into its attached metal heat-sink base. Which mode dominates across the solid contact?",
                ["Conduction", "Convection", "Radiation only", "Evaporation"],
                "A", "Heat travels through the solid by conduction; the fins then transfer heat to surrounding air mainly by convection.", "Medium",
            )),
            _unit(3, "Machine Elements and Power Transmission", [
                _topic("Fasteners", "Bolts, screws and keys."),
                _topic("Shafts and rigid/flexible couplings"),
                _topic("Ball and roller bearings"),
                _topic("Belts and chains"),
            ], weightage=20, mcq=_mcq(
                "Which component supports a rotating shaft while reducing friction?",
                ["Ball bearing", "Gasket", "Solder joint", "Capacitor"],
                "A", "A ball bearing supports rotation while reducing sliding friction.", "Easy",
            )),
            _unit(4, "Manufacturing Processes", [
                _topic("Casting and forming"),
                _topic("Machining", "Drilling, milling and grinding."),
                _topic("Joining", "Soldering and brazing."),
                _topic("Additive manufacturing and CNC concepts"),
            ], weightage=20, mcq=_mcq(
                "Which description best fits 3D printing as an additive process?",
                ["Material is built up layer by layer", "Material is removed only by grinding", "A casting mold is filled and discarded", "Two parts are joined only by bolts"],
                "A", "Additive manufacturing forms an object by adding material in successive layers.", "Medium",
            )),
            _unit(5, "Mechatronics, Robotics and Emerging Mechanical Systems", [
                _topic("Mechatronics and actuators", "DC, stepper and servo motors; hydraulic and pneumatic actuators."),
                _topic("Robot types", "Cartesian, SCARA and articulated robots."),
                _topic("Drone systems", "Airframe, propulsion and flight-controller concept."),
                _topic("Industry 4.0"),
            ], weightage=20, mcq=_mcq(
                "A drone's sensors detect tilt and its controller adjusts motor commands to correct it. What is this an example of?",
                ["Open-loop manual machining", "Sensor-based feedback control", "A passive fastener", "A casting process"],
                "B", "The controller uses sensor feedback to compare actual behavior with the intended state and adjust actuators.", "Hard",
            )),
        ],
        l=2, ncrf_hours=30,
    ),
    _course(
        "AAS151",
        "Applied Physics Lab",
        "BSC",
        1,
        "science-lab",
        "Science laboratory option: Applied Physics Lab OR Applied Chemistry for Smart Systems Lab",
        "Lab",
        7,
        "57-60",
        [
            _unit(1, "List of Experiments (any ten)", [
                _topic("Diffraction grating", "Determine wavelengths of mercury spectral lines using a plane transmission grating."),
                _topic("He-Ne laser", "Determine He-Ne laser wavelength using single-slit diffraction."),
                _topic("Polarimeter", "Determine specific rotation of cane-sugar solution."),
                _topic("Nodal slide", "Determine focal length of a separated two-lens combination and verify the formula."),
                _topic("Planck's constant", "Determine Planck's constant using the photoelectric effect."),
                _topic("Optical fiber", "Measure attenuation in an optical fiber."),
                _topic("Stefan's law", "Verify Stefan's law by the electric method."),
                _topic("Energy band gap", "Determine the energy band gap of a semiconductor."),
                _topic("Hall effect", "Determine Hall coefficient, carrier density and mobility."),
                _topic("Magnetic field of a coil", "Measure magnetic field variation along the axis of a current-carrying coil."),
                _topic("B-H curve", "Draw a specimen's hysteresis curve and determine hysteresis loss."),
                _topic("Carey Foster's bridge", "Determine resistance per unit length and specific resistance."),
                _topic("Electrochemical equivalent", "Determine the electrochemical equivalent of copper."),
                _topic("Coefficient of viscosity", "Determine a liquid's coefficient of viscosity."),
                _topic("Surface tension", "Measure liquid surface tension using capillary rise or a stalagmometer."),
                _topic("Compound pendulum", "Determine acceleration due to gravity."),
                _topic("Moment of inertia", "Determine a flywheel's moment of inertia."),
                _topic("Young's modulus", "Determine Young's modulus using Searle's apparatus."),
                _topic("Franck-Hertz experiment", "Determine first excitation potential and verify discrete atomic transitions."),
                _topic("Solar cell", "Study solar-cell characteristics."),
                _topic("Logic-gate characteristics", "Study transistor-built logic-gate switching characteristics, propagation delay and power."),
            ], kind="Experiment", hours=30),
        ],
        p=2, ncrf_hours=30,
    ),
    _course(
        "AAS152D",
        "Applied Chemistry for Smart Systems Lab",
        "BSC",
        1,
        "science-lab",
        "Science laboratory option: Applied Physics Lab OR Applied Chemistry for Smart Systems Lab",
        "Lab",
        7,
        "61-64",
        [
            _unit(1, "Hardware Materials Experiments", [
                _topic("Electrical conductivity of soldering alloys", "Measure solder-alloy resistivity by four-probe method and compare material selection/RoHS compliance."),
                _topic("Semiconductor band gap", "Determine Ge/Si band gap from temperature-dependent resistance."),
            ], kind="Experiment"),
            _unit(2, "Energy Storage Experiments", [
                _topic("Lithium-ion charge/discharge", "Study curves, capacity, C-rate and cycle efficiency."),
                _topic("Supercapacitor", "Measure capacitance and energy density at different current rates."),
            ], kind="Experiment"),
            _unit(3, "Sensor and Detection Experiments", [
                _topic("pH-sensor calibration", "Calibrate a glass electrode with pH 4, 7 and 10 buffers; plot mV versus pH and calculate sensitivity."),
                _topic("Metal-oxide gas sensor", "Observe resistance, response and recovery for sample gases."),
                _topic("UV-Vis and Beer-Lambert law", "Create a calibration curve and estimate an unknown concentration."),
            ], kind="Experiment"),
            _unit(4, "Nanomaterial and Coating Experiments", [
                _topic("Silver nanoparticle synthesis", "Synthesize by chemical reduction and characterize with UV-Vis."),
                _topic("Contact angle and wettability", "Compare uncoated and hydrophobic-coated surfaces."),
                _topic("Spin-coated thin film", "Prepare a polymer film and measure thickness."),
            ], kind="Experiment"),
            _unit(5, "Green Chemistry and E-waste Experiments", [
                _topic("Atom-economy calculation", "Calculate atom economy for a green chemical process."),
                _topic("Copper recovery from PCB scrap", "Recover copper from a small PCB sample and calculate recovery percentage."),
            ], kind="Experiment"),
        ],
        p=2, ncrf_hours=30,
    ),
    _course(
        "AEE151A",
        "Electrical Engineering Lab",
        "ESC",
        1,
        "engineering-lab",
        "Engineering laboratory option: Electrical Engineering Lab OR Electronics Engineering Lab",
        "Lab",
        8,
        "65-69",
        [
            _unit(1, "DC Circuit Experiments", [
                _topic("Electrical safety", "Insulated tools, earthing and emergency shutdown."),
                _topic("KVL and KCL verification", "Verify KVL in a series circuit and KCL in a parallel circuit."),
                _topic("Thevenin theorem verification", "Measure open-circuit voltage and equivalent resistance; compare loaded terminal voltage."),
            ], kind="Experiment"),
            _unit(2, "AC Circuit Experiments", [
                _topic("AC voltage, current and frequency measurement"),
                _topic("Single-phase series RLC circuit", "Measure V, I, P, reactances, impedance and phase angles."),
                _topic("Series-RLC resonance", "Observe resonance and determine resonant frequency."),
                _topic("Power-factor measurement and correction", "Measure inductive-load power factor and observe capacitor correction."),
            ], kind="Experiment"),
            _unit(3, "Three-Phase Experiments", [
                _topic("Star connection verification", "Verify line/phase voltage and current relationships in a balanced star load."),
                _topic("Two-wattmeter method", "Measure three-phase active power and power factor."),
            ], kind="Experiment"),
            _unit(4, "Transformer Experiments", [
                _topic("Transformer turns ratio and load test", "Measure voltage ratio and calculate efficiency at multiple loads."),
            ], kind="Experiment"),
            _unit(5, "Machines, PV and Safety Experiments", [
                _topic("Electrical laboratory safety practices"),
                _topic("DC-motor speed and direction", "Observe speed changes and direction reversal."),
                _topic("Three-phase induction motor direction reversal"),
                _topic("Solar PV characteristics", "Measure open-circuit voltage, short-circuit current and I-V/P-V curves."),
            ], kind="Experiment"),
        ],
        p=2, ncrf_hours=30,
    ),
    _course(
        "AEC151A",
        "Electronics Engineering Lab",
        "ESC",
        1,
        "engineering-lab",
        "Engineering laboratory option: Electrical Engineering Lab OR Electronics Engineering Lab",
        "Lab",
        8,
        "70-74",
        [
            _unit(1, "Diode Experiments", [
                _topic("Diode V-I characteristics", "Plot forward/reverse curves and identify knee voltage and breakdown."),
                _topic("Half-wave and bridge rectifiers", "Observe waveforms with/without filtering and measure DC output."),
                _topic("Zener regulator", "Measure output and line/load regulation."),
            ], kind="Experiment"),
            _unit(2, "Transistor Switching Experiments", [
                _topic("BJT as LED/relay switch", "Observe cutoff and saturation."),
                _topic("MOSFET PWM motor control", "Observe motor speed change with gate PWM."),
            ], kind="Experiment"),
            _unit(3, "Operational-Amplifier Experiments", [
                _topic("Inverting and non-inverting amplifiers", "Measure and verify circuit gain."),
                _topic("Comparator night-lamp circuit", "Use an LDR and threshold voltage to switch output."),
            ], kind="Experiment"),
            _unit(4, "Digital-Electronics Experiments", [
                _topic("Logic truth-table verification", "Verify gates and De Morgan's theorem."),
                _topic("Half and full adders", "Implement circuits and verify truth tables."),
            ], kind="Experiment"),
            _unit(5, "Emerging Electronics Experiments", [
                _topic("Solar-cell I-V and maximum power point"),
                _topic("IoT temperature/humidity sensor node"),
                _topic("Circuit design/simulation mini-project", "Use a listed circuit and a simulator such as Falstad or Tinkercad."),
            ], kind="Experiment"),
        ],
        p=2, ncrf_hours=30,
    ),
    _course(
        "ACE151E",
        "Computer-Aided Engineering Drawing Lab",
        "ESC",
        2,
        "design-lab",
        "Design laboratory option: Computer-Aided Engineering Drawing Lab OR Innovation & Design Thinking Lab",
        "Lab",
        9,
        "75-79",
        [
            _unit(1, "Drawing standards, sheet layout and CAD environment", [
                _topic("BIS conventions, sheet sizes, title blocks, lines, lettering and dimensioning; CAD coordinates, units, snaps, layers and file management."),
            ], kind="Exercise", hours=3),
            _unit(2, "Geometric constructions and engineering curves", [
                _topic("Polygons, scales, conics, cycloid/involute; CAD draw/modify commands; Bezier/B-spline and geometric transformations."),
            ], kind="Exercise", hours=3),
            _unit(3, "Orthographic projection of points and lines", [
                _topic("Four quadrants, inclined lines, true length and true inclination."),
            ], kind="Exercise", hours=3),
            _unit(4, "Orthographic projection of planes and solids", [
                _topic("First-angle projections of planes, prisms, pyramids, cylinders and cones; third-angle comparison."),
            ], kind="Exercise", hours=3),
            _unit(5, "Sections of solids and true shape", [
                _topic("Section planes, sectional views, hatching and auxiliary projection."),
            ], kind="Exercise", hours=3),
            _unit(6, "Development of lateral surfaces", [
                _topic("Parallel/radial development of solids; cabinet panels and duct transitions."),
            ], kind="Exercise", hours=3),
            _unit(7, "Isometric projection and drawing interpretation", [
                _topic("Convert orthographic and pictorial views; missing-view problems."),
            ], kind="Exercise", hours=3),
            _unit(8, "Geometric transformations and hardware drawing", [
                _topic("Dimension a rack panel/bracket/carrier plate; CAD transformations and homogeneous matrices."),
            ], kind="Exercise", hours=4),
            _unit(9, "Computer-lab/server-room layout", [
                _topic("Workstations, racks, aisles, cabling, power/UPS, ergonomics and hot/cold aisles."),
            ], kind="Exercise", hours=4),
            _unit(10, "Solid modeling and STL export", [
                _topic("Extrude, revolve and Boolean operations; CSG, B-rep, mesh tessellation and STL export."),
            ], kind="Exercise", hours=4),
            _unit(11, "Script-driven and parametric drawing", [
                _topic("Generate a parameterized part in OpenSCAD or DXF from Python; file formats and plotting to scale."),
            ], kind="Exercise", hours=3),
            _unit(12, "CSE-stream mini-project", [
                _topic("Deliver a parametric model, script/parameter table, dimensioned drawing and optional prototype; text-to-CAD/AI and digital-twin concepts."),
            ], kind="Exercise", hours=6),
        ],
        p=0, t=1, ncrf_hours=45,
    ),
    _course(
        "AID151",
        "Innovation & Design Thinking Lab (Project-Based Learning)",
        "SDC",
        2,
        "design-lab",
        "Design laboratory option: Computer-Aided Engineering Drawing Lab OR Innovation & Design Thinking Lab",
        "Lab",
        9,
        "80-83",
        [
            _unit(1, "Introduction to Design Thinking and Innovation", [
                _topic("Design thinking versus conventional problem-solving; Empathize, Define, Ideate, Prototype, Test; innovation versus invention."),
            ], kind="Module", hours=6),
            _unit(2, "Empathize: Understanding the User", [
                _topic("Observation, interviews, surveys, empathy maps, needs/pain points, stakeholder analysis and personas."),
            ], kind="Module", hours=8),
            _unit(3, "Define and Ideate", [
                _topic("Synthesis, point-of-view problem statements, How Might We, brainstorming, SCAMPER, mind maps, impact-effort and dot voting."),
            ], kind="Module", hours=10),
            _unit(4, "Prototype", [
                _topic("Paper/low-fidelity/working/digital prototypes; storyboards; low-cost materials, 3D printing, Tinkercad and Figma/Canva."),
            ], kind="Module", hours=12),
            _unit(5, "Test, Iterate and Pitch", [
                _topic("User feedback, iteration, business-model-canvas basics, value proposition, storytelling and final team pitch."),
            ], kind="Module", hours=9),
        ],
        p=2, ncrf_hours=45,
    ),
    _course(
        "AAS153",
        "Language Lab",
        "AS&H",
        None,
        "language-environment",
        "Non-credit option: Language Lab OR Environment & Sustainability",
        "Lab · Non-credit",
        10,
        "84-86",
        [
            _unit(1, "Interactive Communication Skills Lab", [
                _topic("Self-introduction, video introduction and SWOT"),
                _topic("Professional networking and digital branding"),
                _topic("Emails, notices, agendas, minutes and technical reports"),
                _topic("Group discussion and turn-taking"),
                _topic("Workplace etiquette, negotiation and conflict resolution role-plays"),
                _topic("HR, technical, behavioral and situational mock interviews"),
                _topic("Extempore, JAM and elevator pitch"),
                _topic("Technical and AI-assisted presentations with ethical AI use"),
                _topic("Non-verbal communication", "Kinesics, eye contact, gestures, proxemics, facial expressions and voice modulation."),
                _topic("Listening and phonetics", "IPA basics, pronunciation, stress, intonation, accent neutralization and audio/video comprehension."),
                _topic("Critical-thinking case studies, debate, storytelling and collaboration"),
                _topic("Professional digital portfolio", "Résumé, cover letter, video portfolio and career portfolio."),
            ], kind="Part"),
            _unit(2, "Computer-Assisted Language Learning", [
                _topic("CEFR-aligned self-paced learning", "Target level B2."),
                _topic("Grammar, vocabulary, listening and reading comprehension"),
                _topic("Pronunciation, phonetics, stress, intonation, spoken English and fluency"),
                _topic("Business communication, email writing, interview preparation and presentation skills"),
                _topic("Suggested language-learning software/tools", "The syllabus lists examples and permits institute-selected tools meeting the module criteria."),
            ], kind="Part"),
        ],
        p=0, ncrf_hours=30,
    ),
    _course(
        "AAC101",
        "Environment & Sustainability",
        "NCMC / Audit (AU)",
        0,
        "language-environment",
        "Non-credit option: Language Lab OR Environment & Sustainability",
        "Audit · Non-credit",
        10,
        "87-89",
        [
            _unit(1, "Environment and Ecosystems", [
                _topic("Environmental spheres", "Atmosphere, hydrosphere, lithosphere and biosphere."),
                _topic("Ecosystem structure and function", "Food chains, food webs and basic energy flow."),
                _topic("Biodiversity", "Meaning, importance, threats and conservation."),
            ], hours=6, mcq=_mcq(
                "Which sequence lists the four environmental spheres named in the syllabus?",
                ["Atmosphere, hydrosphere, lithosphere, biosphere", "Troposphere, stratosphere, mesosphere, thermosphere", "Anode, cathode, electrolyte, separator", "Core, cladding, buffer, jacket"],
                "A", "The syllabus names atmosphere, hydrosphere, lithosphere and biosphere as environment components.", "Easy",
            )),
            _unit(2, "Natural Resources and Conservation", [
                _topic("Renewable and non-renewable resources"),
                _topic("Water, forest, land and energy resources; over-exploitation"),
                _topic("Reduce, Reuse, Recycle and rainwater harvesting"),
                _topic("Everyday resource-saving practices"),
            ], hours=6, mcq=_mcq(
                "Which action is an example of resource conservation through rainwater harvesting?",
                ["Collect roof runoff for later use", "Increase single-use packaging", "Leave taps running", "Burn mixed waste"],
                "A", "Rainwater harvesting collects rainfall for storage or recharge, conserving water resources.", "Easy",
            )),
            _unit(3, "Environmental Pollution", [
                _topic("Air pollution: causes, effects and basic control"),
                _topic("Water and soil pollution; prevention"),
                _topic("Noise pollution"),
                _topic("Waste management", "Segregation, composting, recycling, e-waste and plastic-waste awareness."),
            ], hours=6, mcq=_mcq(
                "Which practice supports responsible solid-waste management?",
                ["Segregate waste before suitable treatment", "Mix batteries with food scraps", "Burn plastic in the open", "Dump electronic waste in a drain"],
                "A", "Segregation supports appropriate recycling, composting or safe handling of different waste streams.", "Medium",
            )),
            _unit(4, "Climate Change and Sustainable Development", [
                _topic("Greenhouse effect and global warming"),
                _topic("Climate-change causes and impacts"),
                _topic("Carbon footprint and reduction"),
                _topic("Sustainable development and the 17 SDGs"),
                _topic("Renewable energy awareness", "Solar, wind and biomass."),
            ], hours=6, mcq=_mcq(
                "Which option is listed as a renewable-energy source in the syllabus?",
                ["Solar energy", "Coal", "Petroleum", "Natural gas"],
                "A", "The syllabus names solar, wind and biomass as renewable-energy examples.", "Easy",
            )),
            _unit(5, "Environmental Protection, Law and Engineers", [
                _topic("Environmental protection measures and Indian law overview", "Environment Protection Act, Water Act and Air Act at awareness level."),
                _topic("Roles of individuals, society and technology"),
                _topic("Green campuses and green buildings"),
                _topic("Engineers' role in sustainable design and clean technology"),
                _topic("Environmental ethics"),
            ], hours=6, mcq=_mcq(
                "Which engineering action best supports environmental protection?",
                ["Design a system to reduce material and energy waste", "Ignore lifecycle impacts", "Dispose of all waste together", "Use more energy without measuring it"],
                "A", "Sustainable engineering considers resource use and environmental impacts in design.", "Medium",
            )),
        ],
        l=2, ncrf_hours=30,
        syllabus_note="The detailed course page identifies this as a mandatory non-credit/audit course.",
    ),
    _course(
        "AGP151",
        "General Proficiency",
        "NCMC",
        0,
        "general-proficiency",
        "Mandatory non-credit course",
        "Non-credit",
        11,
        "2-3",
        [],
        p=2, ncrf_hours=30,
        syllabus_note="The official course-structure table lists General Proficiency, but the linked PDF provides no unit or topic breakdown for it.",
    ),
]


# Targeted replacements for malformed/incomplete legacy programming items are
# kept in the AKTU catalog bank; legacy records remain untouched for history.
_programming_units = {
    unit["number"]: unit
    for course in COURSES
    if course["code"] == "ACS101"
    for unit in course["units"]
}
_programming_units[4]["mcqs"] = [
    _mcq(
        'In C, what does the expression "AKTU"[2] evaluate to?',
        ["A", "K", "T", "U"],
        "C",
        "C string indexing starts at zero: indices 0, 1, and 2 contain A, K, and T.",
        "Medium",
    )
]
_programming_units[5]["mcqs"] = [
    _mcq(
        "In Python, what does csv.reader(file) yield for each CSV record?",
        [
            "A list of field strings",
            "A single integer",
            "A NumPy array only",
            "A Matplotlib figure",
        ],
        "A",
        "csv.reader iterates through CSV records and yields each row as a list of strings.",
        "Easy",
    )
]


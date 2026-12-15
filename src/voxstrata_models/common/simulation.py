"""Simulations of a cell model as they run at a point of a tissue simulation.

A cell model runs on the engine core of sbmlsim (sbmlsim-core) as a `CellModel`:
the model with its readouts (selections) and the tolerances of its integrator,
which holds a state. The state is set like the state of the model of a point of
a tissue simulation: reset to the model as loaded and changed value by value (a
compartment keeps the amounts of its species, a concentration sets the amount
in the compartment as it is then). From its state the model is

- simulated over a grid of times (`CellModel.simulate`), one continuous
  integration of the core from the state, after which the model holds the state
  at the end of the grid: a simulation of a point which runs on its own;
- advanced by a step (`CellModel.step`), one integration of the stepper of the
  core from the state, which starts the integrator again: the step of a point
  whose state the tissue simulation changes between the steps (the coupling of
  the cells by operator splitting), at the relative tolerance
  `POINT_RELATIVE_TOLERANCE`.

The readouts are the selections of a simulation of the core (`time`, `[S]`,
`S`, a reaction, a parameter, a compartment) and the rates of change `S'` and
the unscaled elasticities `uec(R, S)` which a tissue simulation exchanges, read
at the state of every row.

The engine core draws no number of `distrib` (matthiaskoenig/sbmlsim-core#251): a
draw in an initial assignment (the random zonation pattern of spt,
`uniform(0, 1)`) is a parameter which is drawn here with the generator of numpy
`numpy.random.default_rng(seed)` whenever the model is reset, of the seed
`DRAW_SEED` unless another is given (`CellModel.seed`), so two runs of one seed
draw the same numbers.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from math import isfinite
from pathlib import Path
from typing import Any

import libsbml
import numpy as np
import pandas as pd
from sbmlsim.model import SBMLModel
from sbmlsim.simulation import Simulation
from sbmlsim.simulator import Simulator

# The tolerances of the integrator for a model at the volumes of a point of a tissue
# simulation (about 1e-12 l). The amounts there are far below an absolute tolerance
# of 1e-12, e.g. 5e-20 mmole of insulin at 1e-13 l, which accepts wrong
# concentrations without an error. The relative tolerance is the one of a coupling,
# whose steps start the integrator again: on the coupling chain of iri_perfusion the
# exchange rates are 30 to 60 times more accurate at 1e-10 than at 1e-8 for 10 to 15 %
# more time, and the error at 1e-8 grows with every restart.
POINT_ABSOLUTE_TOLERANCE = 1e-22
POINT_RELATIVE_TOLERANCE = 1e-10

#: the tolerances of a cell model whose script names none: the absolute tolerance
#: the scripts ran with on roadrunner (its default) and a relative tolerance of
#: 1e-10, at which the rates of the exchange between the fluid and the cell, which
#: amplify an error of the states by the elasticity of the exchange (`uec * rtol *
#: |[S]|`), are within 5.8e-6 of their scale against a simulation at 1e-12 (the
#: states within about 1e-8) and the records of the scripts before the switch to
#: the engine core hold (sbmlsim-compare, `records/before-switch/pkdb_models/tpm`,
#: no finding of iri, fat, acetaminophen and tumor growth); at 1e-8 the exchange
#: rates of the iri liver (`o2_ext'`) are 8.7e-4 off and the records have 61
#: findings, at 1e-6 the rates are about 1e-1 off; it is the relative tolerance of
#: a point
DEFAULT_ABSOLUTE_TOLERANCE = 1e-12
DEFAULT_RELATIVE_TOLERANCE = POINT_RELATIVE_TOLERANCE

#: the most steps of the integrator between two output times
MAXIMUM_NUM_STEPS = 1_000_000

#: the types of the nodes of libsbml of the draws of `distrib`
DISTRIB_DRAWS = frozenset(
    getattr(libsbml, name) for name in dir(libsbml) if name.startswith("AST_DISTRIB_")
)
#: the prefix of the parameter of a draw which the host draws
DRAW_PREFIX = "draw__"
#: the seed of the draws of a model whose script names none
DRAW_SEED = 2026


def _draws(sbml: str) -> tuple[str, dict[str, tuple[float, float]]]:
    """Make the draws of `distrib` in initial assignments parameters of the host.

    Every application of the csymbol `uniform` of `distrib` in the math of an
    initial assignment becomes a constant parameter `draw__<target>_<k>`, which
    `CellModel.reset` draws.

    Args:
        sbml: the SBML of the model.

    Returns:
        The SBML with the parameters of the draws and the bounds of every draw by
        its parameter; the SBML as it is without a draw.

    Raises:
        ValueError: for a draw of another distribution or of bounds which are no
            numbers.
    """
    if "distrib" not in sbml:
        return sbml, {}
    doc: libsbml.SBMLDocument = libsbml.readSBMLFromString(sbml)
    model: libsbml.Model = doc.getModel()
    draws: dict[str, tuple[float, float]] = {}
    for assignment in model.getListOfInitialAssignments():
        target: str = assignment.getSymbol()
        nodes: list[tuple[libsbml.ASTNode, libsbml.ASTNode | None, int]] = [
            (assignment.getMath(), None, 0)
        ]
        while nodes:
            node, parent, index = nodes.pop()
            if node.getType() not in DISTRIB_DRAWS:
                nodes.extend(
                    (node.getChild(k), node, k) for k in range(node.getNumChildren())
                )
                continue
            bounds = [node.getChild(k) for k in range(node.getNumChildren())]
            if (
                node.getType() != libsbml.AST_DISTRIB_FUNCTION_UNIFORM
                or len(bounds) != 2
            ):
                raise ValueError(
                    f"The draw '{node.getName()}' of the initial assignment of '{target}' is "
                    "no uniform draw between two bounds, the one draw the cell "
                    "models draw on the host."
                )
            if not all(bound.isNumber() for bound in bounds):
                raise ValueError(
                    f"The bounds of the uniform draw of '{target}' are no numbers."
                )
            pid = f"{DRAW_PREFIX}{target}_{len(draws)}"
            low, high = (float(bound.getValue()) for bound in bounds)
            draws[pid] = (low, high)
            parameter: libsbml.Parameter = model.createParameter()
            parameter.setId(pid)
            parameter.setValue(0.5 * (low + high))
            parameter.setConstant(True)
            parameter.setUnits("dimensionless")
            name = libsbml.ASTNode(libsbml.AST_NAME)
            name.setName(pid)
            if parent is None:
                assignment.setMath(name)
            else:
                parent.replaceChild(index, name, True)
    return libsbml.writeSBMLToString(doc), draws


def all_selections(model: SBMLModel) -> list[str]:
    """Get the selections of all concentrations, rates and parameters of a model.

    Args:
        model: the loaded model.

    Returns:
        `time`, the concentration of every species (the floating species before
        the boundary species), the rate of every reaction and every global
        parameter, in the order of the model.
    """
    doc: libsbml.SBMLDocument = libsbml.readSBMLFromString(model.sbml)
    sbml_model: libsbml.Model = doc.getModel()
    species = list(sbml_model.getListOfSpecies())
    return (
        ["time"]
        + [f"[{s.getId()}]" for s in species if not s.getBoundaryCondition()]
        + [f"[{s.getId()}]" for s in species if s.getBoundaryCondition()]
        + [r.getId() for r in sbml_model.getListOfReactions()]
        + [
            p.getId()
            for p in sbml_model.getListOfParameters()
            if not p.getId().startswith(DRAW_PREFIX)
        ]
    )


class CellModel:
    """A cell model on the engine core, which holds a state, see the module.

    Attributes:
        model: the loaded model of sbmlsim.
        selections: the readouts of a simulation.
    """

    def __init__(
        self,
        model: SBMLModel,
        simulator: Simulator,
        selections: Sequence[str],
        draws: Mapping[str, tuple[float, float]],
        seed: int,
    ) -> None:
        """Make the model in the state it was loaded in, see `load_model`.

        Raises:
            NotImplementedError: for a model with events, whose state would be
                that of the events as well.
        """
        if model.symbols.events:
            raise NotImplementedError(
                f"The cell model '{model.label}' has events: a cell model holds the "
                "values of its state and no state of its events."
            )
        self.model = model
        self.selections = list(selections)
        self._simulator = simulator
        self._draws = dict(draws)
        #: the seed of the draws of `distrib`, see the module
        self.seed = int(seed)
        self._rng = np.random.default_rng(self.seed)
        self._settings: dict[str, Any] = self.model.request_settings()
        symbols = model.symbols
        self._rules = frozenset(symbols.assignment_rules)
        # Initialize independent inputs before the SBML assignments. Their
        # targets remain available for absolute overrides after initialization.
        dependencies = symbols.initial_assignment_dependencies or {}
        independent = (symbols.parameters | symbols.compartments) - (
            symbols.initial_assignments | symbols.rate_rules | self._rules
        )
        self._initial_inputs = independent.intersection(
            key for keys in dependencies.values() for key in keys
        )
        self._stepper: Any = None
        self._restart()

    def _restart(self, inputs: Mapping[str, float] | None = None) -> None:
        """Start a stepper of the model as loaded, its draws drawn anew."""
        changes = {
            pid: float(self._rng.uniform(low, high))
            for pid, (low, high) in self._draws.items()
        }
        changes.update(inputs or {})
        self._stepper = self.model.loaded.stepper(self._settings, changes or None)

    @property
    def time(self) -> float:
        """The time of the state."""
        return float(self._stepper.time)

    @property
    def settings(self) -> dict[str, Any]:
        """The settings of the integrator of the core, with the tolerance of every state."""
        return dict(self._settings)

    def set_integrator_settings(self, **settings: float | int) -> None:
        """Set settings of the integrator by the names of sbmlsim, the state kept.

        Args:
            settings: e.g. `absolute_tolerance`, `relative_tolerance`,
                `maximum_num_steps`.
        """
        self._simulator.set_integrator_settings(**settings)
        self.model.set_integrator_settings(**settings)
        self._settings = self.model.request_settings()
        old = self._stepper
        self._stepper = self.model.loaded.stepper(self._settings)
        self._stepper.set_parameters(
            {
                k: float(v)
                for k, v in zip(old.parameter_ids, old.parameters, strict=True)
                if k not in self._rules
            }
        )
        self._stepper.set_state(old.state, old.time)

    def reset(self, changes: Mapping[str, float] | None = None) -> None:
        """Reset the model to the state it was loaded in and set the changes.

        Args:
            changes: inputs such as voxel size, reference fluxes and initial
                fractions are applied before initial assignments. Other selections,
                including absolute phase volumes and concentrations, are applied
                afterwards in the given order.
        """
        overrides = dict(changes or {})
        inputs = {
            k: overrides.pop(k) for k in tuple(overrides) if k in self._initial_inputs
        }
        if "Vvoxel" in inputs and (
            not isfinite(inputs["Vvoxel"]) or inputs["Vvoxel"] <= 0
        ):
            raise ValueError("Vvoxel must be finite and positive.")
        if "phi_ext" in inputs and not 0 < inputs["phi_ext"] < 1:
            raise ValueError("phi_ext must be strictly between zero and one.")
        self._restart(inputs)
        self.set_values(overrides)

    def set_values(self, changes: Mapping[str, float]) -> None:
        """Set values of the state by selection, one after the other.

        Args:
            changes: values by selection (`S`, `[S]`, a parameter, a compartment).
        """
        for key in changes:
            if key in self._initial_inputs:
                raise ValueError(f"{key} is an initialization input. Use reset().")
        for key, value in changes.items():
            self._stepper.set_values({key: float(value)})

    def value(self, selection: str) -> float:
        """Get a readout at the state of the model."""
        return float(self._stepper.values([selection])[0])

    def values(self, selections: Sequence[str] | None = None) -> np.ndarray:
        """Get readouts at the state of the model, its selections without them."""
        columns = list(self.selections if selections is None else selections)
        return np.asarray(self._stepper.values(columns), dtype=float)

    def copy(self) -> CellModel:
        """Get a copy of the model in its state, which simulates as this one.

        A copy has its own state, readouts, simulator (the settings of the
        integrator of this model, which `set_integrator_settings` of the copy
        changes for the copy alone) and stream of draws of `distrib`, spawned from
        the generator of this model (`numpy.random.Generator.spawn`), so the draws
        of every copy are fixed by the order in which the copies are made and not
        by the order in which they are reset, also in another process. The copies
        share the loaded model of sbmlsim, whose selections and settings every
        simulation sets: a model and its copies are simulated in one thread.
        """
        copied = object.__new__(CellModel)
        copied.__dict__.update(self.__dict__)
        copied.selections = list(self.selections)
        copied._settings = dict(self._settings)
        # the settings by their names, as the simulator of this model was given them
        settings: Any = dict(self._simulator.integrator_settings)
        copied._simulator = Simulator(n_workers=1, **settings)
        copied._rng = self._rng.spawn(1)[0]
        copied._stepper = self._stepper.copy()
        return copied

    def _state_changes(self) -> dict[str, float]:
        """Get the state and every parameter which no rule assigns, by selection."""
        parameters = zip(
            self._stepper.parameter_ids, self._stepper.parameters, strict=True
        )
        state = zip(self._stepper.state_ids, self._stepper.state, strict=True)
        return {
            **{k: float(v) for k, v in parameters if k not in self._rules},
            **{k: float(v) for k, v in state},
        }

    def simulate(
        self,
        start: float,
        end: float,
        steps: int,
        selections: Sequence[str] | None = None,
    ) -> pd.DataFrame:
        """Simulate the model from its state over equidistant times.

        One continuous integration of the engine core from the state of the model
        at `start` (the values of the state and of every parameter set before the
        initialization of a simulation of sbmlsim) to every time; the model holds
        the state at `end` afterwards.

        Args:
            start: the time of the state [min].
            end: the end time [min].
            steps: the number of intervals.
            selections: the readouts, the selections of the model without them.

        Returns:
            The readouts at the `steps + 1` times.
        """
        columns = list(self.selections if selections is None else selections)
        self.model.set_selections(["time", *self._stepper.state_ids])
        result = self._simulator.simulate(
            self.model,
            Simulation(
                start=float(start),
                end=float(end),
                steps=int(steps),
                preinit_changes=self._state_changes(),
            ),
        )
        rows = []
        for row in np.asarray(result.values, dtype=float):
            self._stepper.set_state(row[1:], float(row[0]))
            rows.append(self._stepper.values(columns))
        return pd.DataFrame(np.asarray(rows, dtype=float), columns=columns)

    def step(self, t: float, dt: float) -> None:
        """Advance the model from its state at `t` by `dt` with the stepper of the core.

        The integrator starts again at `t`, so a chain of steps is integrated one
        interval after the other, as a tissue simulation which changes the state
        between them does.

        Args:
            t: the time of the state [min].
            dt: the step [min].
        """
        if self._stepper.time != t:
            self._stepper.set_state(self._stepper.state, float(t))
        self._stepper.advance(float(t) + float(dt))


def load_model(
    path: Path,
    selections: Sequence[str] | None = None,
    absolute_tolerance: float | None = None,
    relative_tolerance: float | None = None,
    seed: int = DRAW_SEED,
) -> CellModel:
    """Load a model with its selections and the tolerances of the integrator.

    Args:
        path: path of the SBML model.
        selections: the readouts, all concentrations, rates and parameters if None.
        absolute_tolerance: absolute tolerance, for very small volumes of a point,
            `DEFAULT_ABSOLUTE_TOLERANCE` if None.
        relative_tolerance: relative tolerance, `DEFAULT_RELATIVE_TOLERANCE` if None.
        seed: the seed of the draws of the model (`DRAW_SEED`), see the module.

    Returns:
        The model in the state it was loaded in.
    """
    return load_sbml(
        Path(path).read_text(encoding="utf-8"),
        selections,
        absolute_tolerance,
        relative_tolerance,
        seed,
        source=Path(path),
    )


def load_sbml(
    sbml: str,
    selections: Sequence[str] | None = None,
    absolute_tolerance: float | None = None,
    relative_tolerance: float | None = None,
    seed: int = DRAW_SEED,
    source: Path | None = None,
) -> CellModel:
    """Load a model from its SBML, see `load_model`.

    Args:
        sbml: the SBML of the model.
        selections: see `load_model`.
        absolute_tolerance: see `load_model`.
        relative_tolerance: see `load_model`.
        seed: see `load_model`.
        source: the file of the SBML, which is loaded when the model has no draw.

    Returns:
        The model in the state it was loaded in.
    """
    prepared, draws = _draws(sbml)
    simulator = Simulator(
        n_workers=1,
        absolute_tolerance=(
            DEFAULT_ABSOLUTE_TOLERANCE
            if absolute_tolerance is None
            else absolute_tolerance
        ),
        relative_tolerance=(
            DEFAULT_RELATIVE_TOLERANCE
            if relative_tolerance is None
            else relative_tolerance
        ),
        maximum_num_steps=MAXIMUM_NUM_STEPS,
    )
    model = simulator.load(source if source is not None and not draws else prepared)
    return CellModel(
        model,
        simulator,
        all_selections(model) if selections is None else selections,
        draws,
        seed,
    )


def set_values(model: CellModel, changes: Mapping[str, float]) -> None:
    """Reset the model to the state it was loaded in and set the changes.

    Args:
        model: the cell model.
        changes: values of the model by id.
    """
    model.reset(changes)


def load_instances(model: CellModel, n: int) -> list[CellModel]:
    """Create instances of a model in its state.

    Copying the state is faster than loading the model, and the instances keep the
    selections and the integrator settings.

    Args:
        model: the cell model whose state is copied.
        n: number of instances.

    Returns:
        The model instances.
    """
    return [model.copy() for _ in range(n)]


def point_volumes(vol_point: float, f_fluid: float) -> dict[str, float]:
    """Get the volumes of a point of the porous media.

    Args:
        vol_point: [l] volume of the point, fluid and solid phase.
        f_fluid: [dimensionless] fluid fraction of the point.

    Returns:
        The fluid phase `Vext` and the solid phase `Vli` [l].
    """
    return {"Vext": vol_point * f_fluid, "Vli": vol_point * (1 - f_fluid)}


def simulate_steps(
    model: CellModel, tend: float, steps: int, selections: Sequence[str]
) -> pd.DataFrame:
    """Integrate a model step by step and collect its selections.

    The steps of a point of a tissue simulation (`CellModel.step`): every step
    starts the integrator again from the state the step before ended in, as a
    coupling which changes the state between the steps needs; the steps of
    roadrunner's `oneStep(reset=False)`, which this replaced, continued one
    integration. A chain of steps agrees with one simulation within the tolerance
    of the integrator times the number of restarts, so a coupling runs at a tight
    relative tolerance.

    Args:
        model: the model with its changes.
        tend: end time.
        steps: number of steps.
        selections: the readouts.

    Returns:
        The selections at the start and after every step.
    """
    dt = tend / steps
    columns = list(selections)
    rows = [model.values(columns)]
    for k in range(steps):
        model.step(k * dt, dt)
        rows.append(model.values(columns))
    return pd.DataFrame(np.asarray(rows), columns=columns)

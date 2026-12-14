"""Simulations of the zonated liver model: flow, diffusion and metabolism along a sinusoid.

A simulation consists of parts which are simulated one after the other, each with
its changes of the model, e.g., a square peak of the periportal substrate.
"""

import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import libsbml
from pkpdsim.timecourse import SimPart, Simulation, run_simulation
from sbmlsim.model import SBMLModel
from sbmlsim.plot.chart import Chart, ChartAxis, ChartPlot
from sbmlsim.simulator import Simulator

from voxstrata_models.deprecated.spt import MODEL_BASE_PATH, RESULTS_PATH

#: the titles in normal weight, as matplotlib's
FONTS: dict[str, float | str] = {"title_weight": "normal"}


def plot_zonated(
    sim: Simulation, s: pd.DataFrame, n_cells: int = 10, fig_dir: Path = RESULTS_PATH
) -> None:
    """Plot the timecourses of the compartments of the sinusoid.

    Args:
        sim: the simulation
        s: timecourse of the simulation
        n_cells: number of cells of the model
        fig_dir: directory of the figure
    """
    chart = Chart(14 * 72, 9 * 72, title=sim.title, rows=2, columns=3, wspace=0.3, fonts=FONTS)
    titles = [
        "Substrate Periportal-Perivenous",
        "Substrate Sinusoid",
        "Substrate Disse",
        "Product Periportal-Perivenous",
        "Product Sinusoid",
        "Product Disse",
    ]
    ax1, ax2, ax3, ax4, ax5, ax6 = (
        chart.plot(
            k // 3,
            k % 3,
            title=title,
            x=ChartAxis(label="time [s]" if k >= 3 else None),
        )
        for k, title in enumerate(titles)
    )

    time_s = s["time"] * 60

    for ax, sid in [(ax1, "S"), (ax4, "P")]:
        for key, color in [(f"[{sid}_PP]", "black"), (f"[{sid}_PV]", "tab:blue")]:
            ax.curve(
                time_s, s[key], label=key, marker="circle", color=color, width=1.5
            )

    for k in range(n_cells):
        color = f"C{k % 10}"
        for ax, key in [
            (ax2, f"[S_S{k:02}]"),
            (ax3, f"[S_D{k:02}]"),
            (ax5, f"[P_S{k:02}]"),
            (ax6, f"[P_D{k:02}]"),
        ]:
            ax.curve(time_s, s[key], label=key, color=color, width=1.5)

    for ax, sid in [(ax2, "S"), (ax5, "P")]:
        for key, color in [(f"[{sid}_PP]", "black"), (f"[{sid}_PV]", "tab:blue")]:
            ax.curve(time_s, s[key], label=key, color=color, width=1.5)

    chart.save(fig_dir / f"spt_liver_zonated_{sim.sid}.svg")


def concentration_matrices(
    s: pd.DataFrame, n_cells: int
) -> tuple[np.ndarray, np.ndarray]:
    """Get the concentrations of the sinusoid and of the space of Disse as matrices.

    Args:
        s: timecourse of the simulation
        n_cells: number of cells of the model

    Returns:
        The concentrations (time, position, [S, P]) of the sinusoid (with the
        periportal and perivenous compartment) and of the space of Disse.
    """
    mat_sin = np.zeros(shape=(len(s), n_cells + 2, 2))
    for k_sid, sid in enumerate(["S", "P"]):
        mat_sin[:, 0, k_sid] = s[f"[{sid}_PP]"]
        for k_cell in range(n_cells):
            mat_sin[:, k_cell + 1, k_sid] = s[f"[{sid}_S{k_cell:02}]"]
        mat_sin[:, -1, k_sid] = s[f"[{sid}_PV]"]

    mat_dis = np.zeros(shape=(len(s), n_cells, 2))
    for k_sid, sid in enumerate(["S", "P"]):
        for k_cell in range(n_cells):
            mat_dis[:, k_cell, k_sid] = s[f"[{sid}_D{k_cell:02}]"]

    return mat_sin, mat_dis


def _heatmap(ax: ChartPlot, values: np.ndarray, high: float) -> None:
    """Draw a matrix as cells at the indices of its columns and rows.

    Args:
        ax: the plot
        values: the matrix, a row per time point
        high: the value of the upper end of the scale, 0 is the lower end
    """
    n_rows, n_columns = values.shape
    ax.heatmap(
        None,
        None,
        values,
        x_edges=np.arange(n_columns + 1),
        y_edges=np.arange(n_rows + 1),
        scale="Blues",
        low=0.0,
        high=high,
    )


def plot_zonated_heatmap(
    sim: Simulation, s: pd.DataFrame, n_cells: int = 10, fig_dir: Path = RESULTS_PATH
) -> None:
    """Plot the concentrations along the sinusoid over time as heatmaps.

    Args:
        sim: the simulation
        s: timecourse of the simulation
        n_cells: number of cells of the model
        fig_dir: directory of the figure
    """
    chart = Chart(10 * 72, 10 * 72, title=sim.title, rows=2, columns=2, wspace=0.3, fonts=FONTS)
    mat_sin, mat_dis = concentration_matrices(s, n_cells=n_cells)
    max_S = np.max(mat_sin[:, :, 0])
    max_P = np.max(mat_sin[:, :, 1])

    for k, (title, values, high) in enumerate(
        [
            ("Substrate Sinusoid", mat_sin[:, :, 0], max_S),
            ("Substrate Disse", mat_dis[:, :, 0], max_P),
            ("Product Sinusoid", mat_sin[:, :, 1], max_S),
            ("Product Disse", mat_dis[:, :, 1], max_P),
        ]
    ):
        ax = chart.plot(k // 2, k % 2, title=title, legend=False)
        _heatmap(ax, values, high)

    chart.save(fig_dir / f"spt_liver_zonated_{sim.sid}_heatmap.svg")


def plot_video(
    sim: Simulation, s: pd.DataFrame, video_dir: Path, n_cells: int = 10
) -> None:
    """Create a video of the concentrations along the sinusoid with ffmpeg.

    Args:
        sim: the simulation
        s: timecourse of the simulation
        video_dir: directory of the video, the frames (images of the charts,
            which ffmpeg reads) are written into it and removed afterwards
        n_cells: number of cells of the model
    """
    mat_sin, mat_dis = concentration_matrices(s, n_cells=n_cells)
    max_S = np.max(mat_sin[:, :, 0])
    max_P = np.max(mat_sin[:, :, 1])

    video_dir.mkdir(parents=True, exist_ok=True)
    frame_paths: list[Path] = []
    for i in range(len(s)):
        chart = Chart(10 * 72, 2 * 72, title=sim.title, rows=2, columns=2, wspace=0.3, fonts=FONTS)
        for k, (title, values, high) in enumerate(
            [
                ("Substrate Sinusoid", mat_sin[i, :, 0], max_S),
                ("Substrate Disse", mat_sin[i, :, 1], max_S),
                ("Product Sinusoid", mat_dis[i, :, 0], max_P),
                ("Product Disse", mat_dis[i, :, 1], max_P),
            ]
        ):
            ax = chart.plot(k // 2, k % 2, title=title, legend=False)
            _heatmap(ax, np.array([values]), high)
        frame_path = video_dir / f"file{i:03d}.png"
        frame_path.write_bytes(chart.png(dpi=100))
        frame_paths.append(frame_path)

    subprocess.run(
        [
            "ffmpeg",
            "-framerate",
            "30",
            "-i",
            "file%03d.png",
            "-r",
            "30",
            "-pix_fmt",
            "yuv420p",
            f"{sim.title}.mp4",
        ],
        cwd=video_dir,
        check=True,
    )
    for frame_path in frame_paths:
        frame_path.unlink()


def load_model(model_path: Path) -> SBMLModel:
    """Load the zonated model on the engine core, select the concentrations.

    Args:
        model_path: path of the flattened zonated model

    Returns:
        The loaded model, with the tolerances for very small FEM volumes.
    """
    model = Simulator(
        n_workers=1, absolute_tolerance=1e-21, relative_tolerance=1e-15
    ).load(model_path)
    # define which subset of variables is part of the readouts
    document = libsbml.readSBMLFromString(model.sbml)
    species = document.getModel().getListOfSpecies()
    model.set_selections(["time"] + [f"[{s.getId()}]" for s in species])
    return model


def analysis(r: SBMLModel, sim: Simulation, n_cells: int) -> None:
    """Run a simulation and plot it.

    Args:
        r: the loaded zonated model
        sim: the simulation
        n_cells: number of cells of the model
    """
    df = run_simulation(r, sim=sim)
    plot_zonated(sim=sim, s=df, n_cells=n_cells)
    plot_zonated_heatmap(sim=sim, s=df, n_cells=n_cells)


if __name__ == "__main__":
    RESULTS_PATH.mkdir(parents=True, exist_ok=True)

    n_cells = 50
    r = load_model(MODEL_BASE_PATH / f"spt_liver_zonated__{n_cells}_flat.xml")

    # Simulate flow
    sim_flow = Simulation(
        sid="flow",
        title="Flow",
        parts=[
            SimPart(
                tend=1.0 / 60,
                changes={
                    # no diffusion
                    "D_S": 0,  # m2/min, diffusion constant S
                    "D_P": 0,  # m2/min, diffusion constant P
                    # no metabolism
                    "f_metabolism": 0,
                    # periportal concentrations
                    "[S_PP]": 0,  # mM
                    "[P_PP]": 0,  # mM
                },
                steps=100,
            ),
            SimPart(
                tend=2.0 / 60,
                changes={
                    "[S_PP]": 1,  # mM,
                    "[P_PP]": 0,  # mM,
                },
                steps=100,
            ),
            SimPart(
                tend=3.0 / 60,
                changes={
                    "[S_PP]": 0,  # mM
                    "[P_PP]": 0,  # mM
                },
                steps=100,
            ),
        ],
    )
    analysis(r, sim_flow, n_cells=n_cells)

    # Simulate diffusion
    sim_diffusion = Simulation(
        sid="diffusion",
        title="Diffusion",
        parts=[
            SimPart(
                tend=1.0 / 60,
                changes={
                    # no blood flow
                    "v_sin": 0,  # [m_per_s] "flow velocity"
                    # no metabolism
                    "f_metabolism": 0,
                    # periportal concentrations
                    "[S_PP]": 0,  # mM
                    "[P_PP]": 0,  # mM
                },
                steps=100,
            ),
            SimPart(
                tend=2.0 / 60,
                changes={
                    "[S_PP]": 1,  # mM,
                    "[P_PP]": 0,  # mM,
                },
                steps=100,
            ),
            SimPart(
                tend=3.0 / 60,
                changes={
                    "[S_PP]": 0,  # mM
                    "[P_PP]": 0,  # mM
                },
                steps=100,
            ),
        ],
    )
    analysis(r, sim_diffusion, n_cells=n_cells)

    # Simulate flow and diffusion
    sim_flow_diffusion = Simulation(
        sid="flow_diffusion",
        title="Flow & Diffusion",
        parts=[
            SimPart(
                tend=1.0 / 60,
                changes={
                    # no metabolism
                    "f_metabolism": 0,
                    # periportal concentrations
                    "[S_PP]": 0,  # mM
                    "[P_PP]": 0,  # mM
                },
                steps=100,
            ),
            SimPart(
                tend=2.0 / 60,
                changes={
                    "[S_PP]": 1,  # mM,
                    "[P_PP]": 0,  # mM
                },
                steps=100,
            ),
            SimPart(
                tend=3.0 / 60,
                changes={
                    "[S_PP]": 0,  # mM
                    "[P_PP]": 0,  # mM
                },
                steps=100,
            ),
        ],
    )
    analysis(r, sim_flow_diffusion, n_cells=n_cells)

    # metabolism
    sim_metabolism = Simulation(
        sid="flow_diffusion_metabolism",
        title="Flow & Diffusion & Metabolism",
        parts=[
            SimPart(
                tend=1.0 / 60,
                changes={
                    "[S_PP]": 0,  # mM
                    "[P_PP]": 0,  # mM
                },
                steps=100,
            ),
            SimPart(
                tend=2.0 / 60,
                changes={
                    "[S_PP]": 1,  # mM,
                    "[P_PP]": 0,  # mM
                },
                steps=100,
            ),
            SimPart(
                tend=3.0 / 60 * 10,
                changes={
                    "[S_PP]": 0,  # mM
                    "[P_PP]": 0,  # mM
                },
                steps=100,
            ),
        ],
    )
    analysis(r, sim_metabolism, n_cells=n_cells)

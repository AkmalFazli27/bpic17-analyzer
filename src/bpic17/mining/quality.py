"""Soundness and quality evaluation backed by PM4Py.

This module is intentionally GUI-free so it can run inside the existing
``AnalysisWorker`` thread. Every metric is evaluated independently in parallel
child processes (safe under Windows ``spawn``) with explicit timeouts so a
heavy computation such as ``pm4py.check_soundness`` on a large Petri net never
hangs the application. One failure or timeout must never erase the others or
be reported as a misleading zero.
"""

from __future__ import annotations

import atexit
import contextlib
import math
import multiprocessing
import os
import pickle
import queue
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pm4py

from bpic17.mining._contract import (
    MetricValue,
    ModelResult,
    PreparedLog,
    QualityReport,
)

SOUNDNESS_TIMEOUT_SECONDS: float = 30.0
METRIC_TIMEOUT_SECONDS: float = 300.0

_MAX_IDLE_WORKERS: int = 5

_EMPTY_LOG_REASON = (
    "Log kosong, sehingga metrik yang membutuhkan log tidak dapat dihitung."
)
_MISSING_MODEL_REASON = (
    "Model Petri net, initial marking, atau final marking tidak tersedia."
)

_PM4PY_FUNCTIONS: dict[str, str] = {
    "soundness": "check_soundness",
    "fitness": "fitness_token_based_replay",
    "precision": "precision_token_based_replay",
    "generalization": "generalization_tbr",
    "simplicity": "simplicity_petri_net",
}

_LOG_METRICS: frozenset[str] = frozenset(
    {"fitness", "precision", "generalization"}
)


def _elapsed(start: float) -> float:
    return time.perf_counter() - start


def _na(reason: str, seconds: float = 0.0) -> MetricValue:
    return MetricValue(value=None, status="na", reason=reason, seconds=seconds)


def _format_timeout(seconds: float) -> str:
    if float(seconds).is_integer():
        return str(int(seconds))
    return f"{seconds:g}"


def _timeout_reason(metric_name: str, timeout_seconds: float) -> str:
    limit = _format_timeout(timeout_seconds)
    if metric_name == "soundness":
        return (
            f"Pemeriksaan soundness melebihi batas waktu {limit} detik "
            "(net besar)."
        )
    return f"Perhitungan {metric_name} melebihi batas waktu {limit} detik."


def _exception_reason(label: str, exc: Exception) -> str:
    detail = str(exc).strip()
    if detail:
        return f"Gagal menghitung {label}: {type(exc).__name__}: {detail}"
    return f"Gagal menghitung {label}: {type(exc).__name__}."


def _missing_model_reason(model: ModelResult | None) -> str | None:
    if model is None:
        return _MISSING_MODEL_REASON
    if any(
        getattr(model, attribute, None) is None
        for attribute in ("net", "im", "fm")
    ):
        return _MISSING_MODEL_REASON
    return None


def _log_is_empty(prepared: PreparedLog | None) -> bool:
    if prepared is None:
        return True
    log = getattr(prepared, "log", None)
    if log is None:
        return True
    try:
        if len(log) == 0:
            return True
    except TypeError:
        pass
    n_events = getattr(prepared, "n_events", None)
    if isinstance(n_events, int) and n_events <= 0:
        return True
    return False


def _log_metric_unavailable(
    prepared: PreparedLog | None,
    model: ModelResult | None,
) -> str | None:
    missing = _missing_model_reason(model)
    if missing is not None:
        return missing
    if _log_is_empty(prepared):
        return _EMPTY_LOG_REASON
    return None


def _metric_from_number(
    raw: Any,
    label: str,
    start: float,
) -> MetricValue:
    seconds = _elapsed(start)
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return _na(
            f"{label} tidak mengembalikan angka yang valid.",
            seconds,
        )
    if not math.isfinite(value):
        return _na(f"Nilai {label} tidak valid (NaN/inf).", seconds)
    return MetricValue(value=value, status="ok", reason=None, seconds=seconds)


def _parse_soundness_result(
    raw: Any,
    start: float,
) -> tuple[MetricValue, dict | None]:
    diagnostics: dict | None = None
    if isinstance(raw, tuple):
        if not raw:
            return (
                _na(
                    "Pemeriksaan soundness tidak mengembalikan status.",
                    _elapsed(start),
                ),
                None,
            )
        status = raw[0]
        if len(raw) > 1 and isinstance(raw[1], dict):
            diagnostics = raw[1]
    elif isinstance(raw, bool):
        status = raw
    else:
        return (
            _na(
                "Bentuk keluaran pemeriksaan soundness tidak dikenali.",
                _elapsed(start),
            ),
            None,
        )

    if status is None:
        return (
            _na(
                "Pemeriksaan soundness tidak menentukan status Sound/Not Sound.",
                _elapsed(start),
            ),
            diagnostics,
        )

    try:
        value = bool(status)
    except Exception:
        return (
            _na(
                "Status soundness tidak dapat dibaca.",
                _elapsed(start),
            ),
            diagnostics,
        )
    return (
        MetricValue(
            value=value,
            status="ok",
            reason=None,
            seconds=_elapsed(start),
        ),
        diagnostics,
    )


def _evaluate_soundness(
    model: ModelResult | None,
    *,
    fn: Callable[..., Any] | None = None,
) -> tuple[MetricValue, dict | None]:
    start = time.perf_counter()
    missing = _missing_model_reason(model)
    if missing is not None:
        return _na(missing), None

    check_fn = fn if fn is not None else pm4py.check_soundness
    try:
        raw = check_fn(model.net, model.im, model.fm)
    except Exception as exc:
        return _na(_exception_reason("soundness", exc), _elapsed(start)), None

    return _parse_soundness_result(raw, start)


def _evaluate_fitness(
    prepared: PreparedLog | None,
    model: ModelResult | None,
    *,
    fn: Callable[..., Any] | None = None,
) -> MetricValue:
    start = time.perf_counter()
    unavailable = _log_metric_unavailable(prepared, model)
    if unavailable is not None:
        return _na(unavailable)

    fitness_fn = fn if fn is not None else pm4py.fitness_token_based_replay
    try:
        raw = fitness_fn(prepared.log, model.net, model.im, model.fm)
    except Exception as exc:
        return _na(_exception_reason("fitness", exc), _elapsed(start))

    if not isinstance(raw, dict):
        return _na(
            "Keluaran fitness tidak berbentuk kamus yang diharapkan.",
            _elapsed(start),
        )
    if "log_fitness" not in raw:
        return _na(
            "Keluaran fitness tidak memuat nilai 'log_fitness'.",
            _elapsed(start),
        )
    return _metric_from_number(raw["log_fitness"], "fitness", start)


def _evaluate_precision(
    prepared: PreparedLog | None,
    model: ModelResult | None,
    *,
    fn: Callable[..., Any] | None = None,
) -> MetricValue:
    start = time.perf_counter()
    unavailable = _log_metric_unavailable(prepared, model)
    if unavailable is not None:
        return _na(unavailable)

    precision_fn = fn if fn is not None else pm4py.precision_token_based_replay
    try:
        raw = precision_fn(prepared.log, model.net, model.im, model.fm)
    except Exception as exc:
        return _na(_exception_reason("precision", exc), _elapsed(start))
    return _metric_from_number(raw, "precision", start)


def _evaluate_generalization(
    prepared: PreparedLog | None,
    model: ModelResult | None,
    *,
    fn: Callable[..., Any] | None = None,
) -> MetricValue:
    start = time.perf_counter()
    unavailable = _log_metric_unavailable(prepared, model)
    if unavailable is not None:
        return _na(unavailable)

    gen_fn = fn if fn is not None else pm4py.generalization_tbr
    try:
        raw = gen_fn(prepared.log, model.net, model.im, model.fm)
    except Exception as exc:
        return _na(_exception_reason("generalization", exc), _elapsed(start))
    return _metric_from_number(raw, "generalization", start)


def _evaluate_simplicity(
    model: ModelResult | None,
    *,
    fn: Callable[..., Any] | None = None,
) -> MetricValue:
    start = time.perf_counter()
    missing = _missing_model_reason(model)
    if missing is not None:
        return _na(missing)

    simplicity_fn = fn if fn is not None else pm4py.simplicity_petri_net
    try:
        raw = simplicity_fn(model.net, model.im, model.fm)
    except Exception as exc:
        return _na(_exception_reason("simplicity", exc), _elapsed(start))
    return _metric_from_number(raw, "simplicity", start)


def _evaluate_metric_in_process(
    metric_name: str,
    prepared: PreparedLog | None,
    model: ModelResult | None,
    fn: Callable[..., Any],
) -> tuple[MetricValue, dict | None]:
    if metric_name == "soundness":
        return _evaluate_soundness(model, fn=fn)
    if metric_name == "fitness":
        return _evaluate_fitness(prepared, model, fn=fn), None
    if metric_name == "precision":
        return _evaluate_precision(prepared, model, fn=fn), None
    if metric_name == "generalization":
        return _evaluate_generalization(prepared, model, fn=fn), None
    if metric_name == "simplicity":
        return _evaluate_simplicity(model, fn=fn), None
    raise ValueError(f"Metrik tidak dikenal: {metric_name!r}")


def _is_picklable_callable(fn: Any) -> bool:
    name = getattr(fn, "__name__", "")
    qualname = getattr(fn, "__qualname__", "")
    if not name or name == "<lambda>" or "<locals>" in qualname:
        return False
    try:
        pickle.dumps(fn)
    except Exception:
        return False
    return True


def _resolve_fn_spec(metric_name: str) -> tuple[str, Any] | None:
    """Return a picklable spec for child processes, or ``None`` if unpicklable."""
    attr = _PM4PY_FUNCTIONS[metric_name]
    fn = getattr(pm4py, attr)
    module = getattr(fn, "__module__", "") or ""
    if module == "pm4py" or module.startswith("pm4py."):
        return ("pm4py", attr)
    if _is_picklable_callable(fn):
        return ("callable", fn)
    return None


def _sanitize_diagnostics(diagnostics: dict | None) -> dict | None:
    if diagnostics is None:
        return None
    try:
        pickle.dumps(diagnostics)
        return diagnostics
    except Exception:
        return {str(key): str(value) for key, value in diagnostics.items()}


def _worker_loop(
    task_queue: multiprocessing.Queue,
    done_queue: multiprocessing.Queue,
) -> None:
    """Reusable child-process loop (safe for Windows ``spawn``).

    Keeps PM4Py imported across calls while allowing the parent to hard-kill
    any individual worker process that exceeds its timeout.
    """
    while True:
        task = task_queue.get()
        if task is None:
            break

        task_id, metric_name, fn_spec, model_path, log_path, result_path = task
        try:
            with open(model_path, "rb") as fh:
                net, im, fm = pickle.load(fh)

            log = None
            if log_path is not None:
                with open(log_path, "rb") as fh:
                    log = pickle.load(fh)

            kind, target = fn_spec
            fn = getattr(pm4py, target) if kind == "pm4py" else target

            model_proxy = ModelResult(
                algorithm="",
                params={},
                net=net,
                im=im,
                fm=fm,
                n_cases=0,
                n_events=0,
                discovery_seconds=0.0,
                pm4py_version="",
                data_signature="",
            )
            prepared_proxy = (
                PreparedLog(
                    log=log,
                    signature="",
                    n_cases=len(log) if hasattr(log, "__len__") else 1,
                    n_events=1,
                    warnings=[],
                )
                if log is not None
                else None
            )

            metric_value, diagnostics = _evaluate_metric_in_process(
                metric_name,
                prepared_proxy,
                model_proxy,
                fn,
            )
            payload = (metric_value, _sanitize_diagnostics(diagnostics))
        except Exception as exc:
            payload = (
                _na(_exception_reason(metric_name, exc), 0.0),
                None,
            )

        with open(result_path, "wb") as fh:
            pickle.dump(payload, fh)
        done_queue.put(task_id)


@dataclass
class _WorkerHandle:
    process: multiprocessing.Process
    task_queue: multiprocessing.Queue
    done_queue: multiprocessing.Queue


_POOL_LOCK = threading.Lock()
_IDLE_WORKERS: list[_WorkerHandle] = []
_TASK_COUNTER = 0


@contextlib.contextmanager
def _single_thread_blas_env():
    """Limit BLAS/OpenMP thread pools inherited by spawned child processes.

    Prevents Windows DLL initialization / virtual-memory exhaustion when
    multiple child processes import PM4Py (numpy/scipy/cvxopt) simultaneously.
    """
    keys = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
    previous = {k: os.environ.get(k) for k in keys}
    try:
        for k in keys:
            os.environ.setdefault(k, "1")
        yield
    finally:
        for k, old_val in previous.items():
            if old_val is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = old_val


def _kill_worker(handle: _WorkerHandle) -> None:
    """Force-stop and reap a single child worker process."""
    proc = handle.process
    try:
        if proc.is_alive():
            proc.terminate()
            proc.join(timeout=2.0)
        if proc.is_alive():
            proc.kill()
            proc.join(timeout=2.0)
        else:
            proc.join(timeout=0.5)
    except Exception:
        pass
    finally:
        for q in (handle.task_queue, handle.done_queue):
            try:
                q.close()
                q.cancel_join_thread()
            except Exception:
                pass
        try:
            proc.close()
        except Exception:
            pass


def _spawn_worker() -> _WorkerHandle:
    ctx = multiprocessing.get_context("spawn")
    task_queue = ctx.Queue()
    done_queue = ctx.Queue()
    proc = ctx.Process(
        target=_worker_loop,
        args=(task_queue, done_queue),
        daemon=True,
    )
    with _single_thread_blas_env():
        proc.start()
    return _WorkerHandle(
        process=proc,
        task_queue=task_queue,
        done_queue=done_queue,
    )


def _acquire_worker() -> _WorkerHandle:
    with _POOL_LOCK:
        while _IDLE_WORKERS:
            handle = _IDLE_WORKERS.pop()
            if handle.process.is_alive():
                return handle
            _kill_worker(handle)
    return _spawn_worker()


def _release_worker(handle: _WorkerHandle) -> None:
    if not handle.process.is_alive():
        _kill_worker(handle)
        return
    with _POOL_LOCK:
        if len(_IDLE_WORKERS) < _MAX_IDLE_WORKERS:
            _IDLE_WORKERS.append(handle)
            return
    _kill_worker(handle)


def _next_task_id() -> int:
    global _TASK_COUNTER
    with _POOL_LOCK:
        _TASK_COUNTER += 1
        return _TASK_COUNTER


def _shutdown_idle_workers() -> None:
    with _POOL_LOCK:
        handles = list(_IDLE_WORKERS)
        _IDLE_WORKERS.clear()
    for handle in handles:
        try:
            if handle.process.is_alive():
                handle.task_queue.put_nowait(None)
                handle.process.join(timeout=1.0)
        except Exception:
            pass
        _kill_worker(handle)


atexit.register(_shutdown_idle_workers)


def _run_threaded_metric(
    metric_name: str,
    prepared: PreparedLog | None,
    model: ModelResult | None,
    fn: Callable[..., Any],
    timeout_seconds: float,
) -> tuple[MetricValue, dict | None]:
    """Fallback for unpicklable monkeypatched callables in unit tests."""
    holder: list[tuple[MetricValue, dict | None]] = []
    start = time.perf_counter()

    def _target() -> None:
        holder.append(
            _evaluate_metric_in_process(metric_name, prepared, model, fn)
        )

    thread = threading.Thread(target=_target, daemon=True)
    thread.start()
    thread.join(timeout=timeout_seconds)
    if thread.is_alive() or not holder:
        return (
            _na(_timeout_reason(metric_name, timeout_seconds), _elapsed(start)),
            None,
        )
    return holder[0]


def _metric_timeout(
    metric_name: str,
    soundness_timeout: float | None = None,
) -> float:
    if metric_name == "soundness":
        if soundness_timeout is not None:
            return float(soundness_timeout)
        return float(SOUNDNESS_TIMEOUT_SECONDS)
    return float(METRIC_TIMEOUT_SECONDS)


def evaluate_quality(
    prepared: PreparedLog,
    model: ModelResult,
    *,
    include_soundness: bool = True,
    include_precision: bool = True,
    soundness_timeout: float | None = None,
) -> QualityReport:
    """Evaluate soundness and the four PM4Py quality dimensions in parallel.

    ``prepared.log`` must be a PM4Py ``EventLog``. Each metric runs in its own
    child process with an explicit timeout (``soundness_timeout`` or
    ``SOUNDNESS_TIMEOUT_SECONDS`` for soundness, ``METRIC_TIMEOUT_SECONDS`` for
    the remaining metrics) so one slow or failing metric becomes ``N/A`` with a
    clear reason without blocking or erasing the others.
    """
    metric_order = (
        "soundness",
        "fitness",
        "precision",
        "generalization",
        "simplicity",
    )
    results: dict[str, tuple[MetricValue, dict | None]] = {}
    process_specs: dict[str, tuple[str, Any]] = {}
    thread_tasks: dict[str, Callable[..., Any]] = {}

    for name in metric_order:
        if name == "soundness" and not include_soundness:
            results[name] = (
                _na("Pemeriksaan soundness dilewati oleh pengguna."),
                None,
            )
            continue
        if name == "precision" and not include_precision:
            results[name] = (
                _na("Pemeriksaan precision dilewati oleh pengguna."),
                None,
            )
            continue

        if name in _LOG_METRICS:
            unavailable = _log_metric_unavailable(prepared, model)
        else:
            unavailable = _missing_model_reason(model)

        if unavailable is not None:
            results[name] = (_na(unavailable), None)
            continue

        spec = _resolve_fn_spec(name)
        if spec is not None:
            process_specs[name] = spec
        else:
            thread_tasks[name] = getattr(pm4py, _PM4PY_FUNCTIONS[name])

    # Run any unpicklable (e.g. lambda-monkeypatched) tasks concurrently in threads.
    thread_results: dict[str, tuple[MetricValue, dict | None]] = {}
    threads: list[threading.Thread] = []
    for name, fn in thread_tasks.items():
        timeout_s = _metric_timeout(name, soundness_timeout)

        def _runner(
            metric_name: str = name,
            callable_fn: Callable[..., Any] = fn,
            limit: float = timeout_s,
        ) -> None:
            thread_results[metric_name] = _run_threaded_metric(
                metric_name,
                prepared,
                model,
                callable_fn,
                limit,
            )

        t = threading.Thread(target=_runner, daemon=True)
        t.start()
        threads.append(t)

    # Run picklable / real PM4Py metrics in parallel child processes.
    if process_specs:
        with tempfile.TemporaryDirectory(prefix="bpic17_quality_") as tmp_dir:
            tmp_path = Path(tmp_dir)
            model_pkl = tmp_path / "model.pkl"
            log_pkl = tmp_path / "log.pkl"

            model_pickled = False
            log_pickled = False
            try:
                with open(model_pkl, "wb") as fh:
                    pickle.dump((model.net, model.im, model.fm), fh)
                model_pickled = True
                if any(name in _LOG_METRICS for name in process_specs):
                    with open(log_pkl, "wb") as fh:
                        pickle.dump(prepared.log, fh)
                    log_pickled = True
            except Exception:
                model_pickled = False

            if not model_pickled:
                for name in process_specs:
                    fn = getattr(pm4py, _PM4PY_FUNCTIONS[name])
                    results[name] = _run_threaded_metric(
                        name,
                        prepared,
                        model,
                        fn,
                        _metric_timeout(name, soundness_timeout),
                    )
            else:
                active: dict[
                    str,
                    tuple[_WorkerHandle, int, Path, float, float],
                ] = {}
                try:
                    for name, spec in process_specs.items():
                        timeout_s = _metric_timeout(name, soundness_timeout)
                        res_pkl = tmp_path / f"result_{name}.pkl"
                        use_log = (
                            str(log_pkl)
                            if (name in _LOG_METRICS and log_pickled)
                            else None
                        )
                        handle = _acquire_worker()
                        task_id = _next_task_id()
                        started_at = time.perf_counter()
                        handle.task_queue.put(
                            (
                                task_id,
                                name,
                                spec,
                                str(model_pkl),
                                use_log,
                                str(res_pkl),
                            )
                        )
                        active[name] = (
                            handle,
                            task_id,
                            res_pkl,
                            started_at,
                            started_at + timeout_s,
                        )

                    pending = set(active.keys())
                    while pending:
                        now = time.perf_counter()

                        for name in list(pending):
                            handle, task_id, res_pkl, started_at, deadline = active[
                                name
                            ]
                            finished = False
                            try:
                                while True:
                                    done_id = handle.done_queue.get_nowait()
                                    if done_id == task_id:
                                        finished = True
                                        break
                            except queue.Empty:
                                pass

                            if finished:
                                if res_pkl.is_file():
                                    try:
                                        with open(res_pkl, "rb") as fh:
                                            results[name] = pickle.load(fh)
                                    except Exception as exc:
                                        results[name] = (
                                            _na(
                                                _exception_reason(name, exc),
                                                _elapsed(started_at),
                                            ),
                                            None,
                                        )
                                else:
                                    results[name] = (
                                        _na(
                                            f"Gagal menghitung {name}: hasil evaluasi tidak ditemukan.",
                                            _elapsed(started_at),
                                        ),
                                        None,
                                    )
                                _release_worker(handle)
                                active.pop(name, None)
                                pending.discard(name)
                                continue

                            if not handle.process.is_alive():
                                exit_code = handle.process.exitcode
                                _kill_worker(handle)
                                results[name] = (
                                    _na(
                                        f"Gagal menghitung {name}: proses evaluasi "
                                        f"berhenti tidak terduga (kode keluar {exit_code}).",
                                        _elapsed(started_at),
                                    ),
                                    None,
                                )
                                active.pop(name, None)
                                pending.discard(name)
                                continue

                            if now >= deadline:
                                _kill_worker(handle)
                                timeout_s = deadline - started_at
                                results[name] = (
                                    _na(
                                        _timeout_reason(name, timeout_s),
                                        round(timeout_s, 3),
                                    ),
                                    None,
                                )
                                active.pop(name, None)
                                pending.discard(name)

                        if pending:
                            next_deadline = min(
                                active[name][4] for name in pending
                            )
                            wait_s = max(
                                0.01, min(0.05, next_deadline - time.perf_counter())
                            )
                            time.sleep(wait_s)
                finally:
                    for handle, _tid, _res_pkl, _s, _d in list(active.values()):
                        _kill_worker(handle)

    for t in threads:
        t.join()
    results.update(thread_results)

    soundness_val, diagnostics = results["soundness"]
    return QualityReport(
        soundness=soundness_val,
        fitness=results["fitness"][0],
        precision=results["precision"][0],
        generalization=results["generalization"][0],
        simplicity=results["simplicity"][0],
        diagnostics=diagnostics,
    )


__all__ = [
    "METRIC_TIMEOUT_SECONDS",
    "SOUNDNESS_TIMEOUT_SECONDS",
    "evaluate_quality",
]

"""Cloud World Model Python SDK — CloudWorldModel client."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
import urllib.parse
import urllib.request
import urllib.error

from .types import (
    Simulation,
    SimulateStepResult,
    CreateRlEnvironmentResult,
    RlEpisodeConfig,
    RlAction,
    RlStepResult,
    ChaosJob,
    MultiCloudJob,
    PredictionJob,
    AsyncJobRef,
    ApiKey,
    CreateApiKeyResult,
)

def _async_job_ref(job_id: str) -> AsyncJobRef:
    return {"jobId": job_id}  # type: ignore[return-value]


class CwmError(Exception):
    """Raised when the Cloud World Model API returns an error response."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"HTTP {status_code}: {message}")
        self.status_code = status_code
        self.message = message


@dataclass
class CloudWorldModel:
    """Client for the Cloud World Model simulation API.

    Args:
        base_url: Base URL of the CWM server, e.g. ``https://your-app.replit.app``.
        api_key: Bearer token obtained from ``POST /api/keys``.
    """

    base_url: str
    api_key: str = ""

    def _request(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Make an authenticated HTTP request and return parsed JSON."""
        url = self.base_url.rstrip("/") + path

        data: Optional[bytes] = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")

        headers: Dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                payload = json.loads(raw)
                msg = payload.get("error") or payload.get("message") or str(payload)
            except Exception:
                msg = raw.decode("utf-8", errors="replace")
            raise CwmError(exc.code, msg) from exc

    # ------------------------------------------------------------------ #
    # Simulations                                                          #
    # ------------------------------------------------------------------ #

    def create_simulation(self, spec: Dict[str, Any]) -> Simulation:
        """Create a new simulation from a spec dict.

        The spec should include at least ``name`` and ``resources``.
        Returns the created :class:`~cwm.types.Simulation` object.
        """
        return self._request("POST", "/api/simulations", body=spec)

    def get_simulation(self, simulation_id: str) -> Simulation:
        """Fetch the current state of a simulation by ID."""
        return self._request("GET", f"/api/simulations/{simulation_id}")

    def list_simulations(self) -> List[Simulation]:
        """Return all simulations visible to the current API key."""
        return self._request("GET", "/api/simulations")

    def simulate_step(
        self,
        simulation_id: str,
        traffic: Optional[float] = None,
        beginner_mode: bool = False,
    ) -> SimulateStepResult:
        """Advance the simulation by one tick and return the resulting metrics.

        Args:
            simulation_id: ID of the simulation to step.
            traffic: Optional RPS value to inject before stepping.
            beginner_mode: Request simplified AI explanations.

        Returns:
            :class:`~cwm.types.SimulateStepResult` with ``metrics``,
            ``simulation``, and ``events`` fields.
        """
        body: Dict[str, Any] = {"beginnerMode": beginner_mode}
        if traffic is not None:
            body["traffic"] = traffic
        return self._request("POST", f"/api/simulations/{simulation_id}/step", body=body)

    # ------------------------------------------------------------------ #
    # RL Environments                                                       #
    # ------------------------------------------------------------------ #

    def create_rl_environment(
        self,
        simulation_id: str,
        episode_config: Optional[RlEpisodeConfig] = None,
    ) -> CreateRlEnvironmentResult:
        """Create a Gym-compatible RL environment linked to a simulation.

        Args:
            simulation_id: The simulation to wrap.
            episode_config: Optional episode configuration dict with keys:
                ``maxSteps`` (default 300), ``initialTraffic`` (default 10000),
                ``targetSLA``, ``enableFailures``, ``targetTrafficPattern``.

        Returns:
            :class:`~cwm.types.CreateRlEnvironmentResult` with ``environment``
            and ``observation`` fields.
        """
        cfg: Dict[str, Any] = episode_config or {"maxSteps": 300}
        return self._request(
            "POST",
            "/api/rl/environments",
            body={"simulationId": simulation_id, "episodeConfig": cfg},
        )

    def rl_step(self, env_id: str, action: RlAction) -> RlStepResult:
        """Execute one RL step.

        Args:
            env_id: RL environment ID.
            action: Action dict with ``type`` (one of ``adjust_threshold``,
                ``scale_out``, ``scale_in``, ``add_resource``,
                ``remove_resource``) and optional ``parameters`` dict.

        Returns:
            :class:`~cwm.types.RlStepResult` with ``observation``, ``reward``,
            ``done``, and ``info`` fields.
        """
        return self._request(
            "POST",
            f"/api/rl/environments/{env_id}/step",
            body={"action": action},
        )

    def rl_reset(self, env_id: str) -> Dict[str, Any]:
        """Reset the RL environment to start a new episode.

        Returns a dict with ``observation``.
        """
        return self._request("POST", f"/api/rl/environments/{env_id}/reset")

    def get_rl_observation(self, env_id: str) -> Dict[str, Any]:
        """Return the current observation without taking a step."""
        return self._request("GET", f"/api/rl/environments/{env_id}/observation")

    # ------------------------------------------------------------------ #
    # Chaos Engineering                                                    #
    # ------------------------------------------------------------------ #

    def list_chaos_scenarios(self) -> List[Dict[str, Any]]:
        """Return all built-in chaos scenarios (no auth required)."""
        return self._request("GET", "/api/chaos/scenarios")

    def run_chaos(
        self,
        simulation_id: str,
        scenario_id: Optional[str] = None,
        custom_injections: Optional[List[Dict[str, Any]]] = None,
        duration: int = 300,
        webhook_url: Optional[str] = None,
    ) -> AsyncJobRef:
        """Start an asynchronous chaos experiment.

        Args:
            simulation_id: Target simulation.
            scenario_id: A built-in scenario ID (e.g. ``az_outage``).
            custom_injections: List of custom injection configs.
            duration: Experiment length in simulation ticks.
            webhook_url: Optional HTTPS URL to receive completion callbacks.

        Returns:
            :class:`~cwm.types.AsyncJobRef` with ``jobId``.
        """
        body: Dict[str, Any] = {
            "simulationId": simulation_id,
            "duration": duration,
        }
        if scenario_id:
            body["scenarioId"] = scenario_id
        if custom_injections:
            body["customInjections"] = custom_injections
        if webhook_url:
            body["webhookUrl"] = webhook_url
        resp = self._request("POST", "/api/chaos/run", body=body)
        return _async_job_ref(resp["job"]["id"])

    def get_chaos_job(self, job_id: str) -> ChaosJob:
        """Poll the status of a chaos job."""
        return self._request("GET", f"/api/chaos/jobs/{job_id}")

    def get_chaos_results(self, job_id: str) -> ChaosJob:
        """Return the full results of a completed chaos job."""
        return self._request("GET", f"/api/chaos/jobs/{job_id}/results")

    def wait_for_chaos_job(
        self,
        job_id: str,
        poll_interval: float = 2.0,
        timeout: float = 300.0,
    ) -> ChaosJob:
        """Block until a chaos job reaches a terminal state and return the results.

        Polls ``GET /api/chaos/jobs/{job_id}`` every *poll_interval* seconds
        until ``status`` is ``"completed"`` or ``"failed"``.  Raises
        :class:`TimeoutError` if *timeout* seconds elapse without a terminal
        state, and :class:`CwmError` if the job itself reports a failure.

        Args:
            job_id: The chaos job ID returned by :meth:`run_chaos`.
            poll_interval: Seconds to wait between status checks (default 2).
            timeout: Maximum total seconds to wait before raising
                :class:`TimeoutError` (default 300).

        Returns:
            The completed :class:`~cwm.types.ChaosJob` with full results.

        Raises:
            TimeoutError: If the job does not finish within *timeout* seconds.
            CwmError: If the job finishes with ``status == "failed"``.
        """
        if not (isinstance(poll_interval, (int, float)) and poll_interval > 0):
            raise ValueError(f"poll_interval must be a positive number, got {poll_interval!r}")
        if not (isinstance(timeout, (int, float)) and timeout > 0):
            raise ValueError(f"timeout must be a positive number, got {timeout!r}")
        deadline = time.monotonic() + timeout
        while True:
            job = self.get_chaos_job(job_id)
            status = job["status"]
            if status == "completed":
                return self.get_chaos_results(job_id)
            if status in ("failed", "cancelled"):
                raise CwmError(0, f"Chaos job {job_id} ended with status '{status}': {job.get('error') or 'no details'}")
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"Chaos job {job_id} did not complete within {timeout}s "
                    f"(last status: {status!r})"
                )
            time.sleep(poll_interval)

    # ------------------------------------------------------------------ #
    # Multi-Cloud Strategy                                                 #
    # ------------------------------------------------------------------ #

    def explore_multicloud(
        self,
        workload: Dict[str, Any],
        optimization_weights: Optional[Dict[str, float]] = None,
        webhook_url: Optional[str] = None,
    ) -> AsyncJobRef:
        """Start an asynchronous multi-cloud strategy exploration job.

        ``workload`` must include the following keys (all required by the API):
        ``computeInstances``, ``databaseInstances``, ``storageGB``,
        ``trafficRPS``, ``latencyRequirementMs``, ``primaryRegion``.

        Args:
            workload: Workload profile dict.
            optimization_weights: Dict with keys ``cost``, ``latency``,
                ``vendorLockIn`` (values 0–1).
            webhook_url: Optional HTTPS URL to receive completion callbacks.

        Returns:
            :class:`~cwm.types.AsyncJobRef` with ``jobId``.
        """
        body: Dict[str, Any] = {"workloadProfile": workload}
        if optimization_weights:
            body["optimizationWeights"] = optimization_weights
        if webhook_url:
            body["webhookUrl"] = webhook_url
        resp = self._request("POST", "/api/multi-cloud/explore", body=body)
        return _async_job_ref(resp["job"]["id"])

    def get_multicloud_job(self, job_id: str) -> MultiCloudJob:
        """Poll the status of a multi-cloud exploration job."""
        return self._request("GET", f"/api/multi-cloud/jobs/{job_id}")

    def get_multicloud_results(self, job_id: str) -> MultiCloudJob:
        """Return the ranked strategies from a completed multi-cloud job."""
        return self._request("GET", f"/api/multi-cloud/jobs/{job_id}/results")

    def wait_for_multicloud_job(
        self,
        job_id: str,
        poll_interval: float = 2.0,
        timeout: float = 300.0,
    ) -> MultiCloudJob:
        """Block until a multi-cloud exploration job reaches a terminal state and return the results.

        Polls ``GET /api/multi-cloud/jobs/{job_id}`` every *poll_interval*
        seconds until ``status`` is ``"completed"`` or ``"failed"``.  Raises
        :class:`TimeoutError` if *timeout* seconds elapse without a terminal
        state, and :class:`CwmError` if the job itself reports a failure.

        Args:
            job_id: The multi-cloud job ID returned by :meth:`explore_multicloud`.
            poll_interval: Seconds to wait between status checks (default 2).
            timeout: Maximum total seconds to wait before raising
                :class:`TimeoutError` (default 300).

        Returns:
            The completed :class:`~cwm.types.MultiCloudJob` with ranked strategies.

        Raises:
            TimeoutError: If the job does not finish within *timeout* seconds.
            CwmError: If the job finishes with ``status == "failed"``.
        """
        if not (isinstance(poll_interval, (int, float)) and poll_interval > 0):
            raise ValueError(f"poll_interval must be a positive number, got {poll_interval!r}")
        if not (isinstance(timeout, (int, float)) and timeout > 0):
            raise ValueError(f"timeout must be a positive number, got {timeout!r}")
        deadline = time.monotonic() + timeout
        while True:
            job = self.get_multicloud_job(job_id)
            status = job["status"]
            if status == "completed":
                return self.get_multicloud_results(job_id)
            if status in ("failed", "cancelled"):
                raise CwmError(0, f"Multi-cloud job {job_id} ended with status '{status}': {job.get('error') or 'no details'}")
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"Multi-cloud job {job_id} did not complete within {timeout}s "
                    f"(last status: {status!r})"
                )
            time.sleep(poll_interval)

    # ------------------------------------------------------------------ #
    # Predictive Scaling                                                   #
    # ------------------------------------------------------------------ #

    def validate_prediction(
        self,
        simulation_id: str,
        traffic_forecast: Dict[str, Any],
        test_steps: int = 100,
        webhook_url: Optional[str] = None,
    ) -> AsyncJobRef:
        """Start an asynchronous prediction validation job.

        Validates the given simulation's infrastructure against a traffic forecast
        and returns a job reference that can be polled or passed to
        :meth:`wait_for_prediction_job`.

        Args:
            simulation_id: ID of the simulation to validate.
            traffic_forecast: Traffic forecast dict (see API docs for schema).
            test_steps: Number of simulation ticks to test (default 100).
            webhook_url: Optional HTTPS URL to receive completion callbacks.

        Returns:
            :class:`~cwm.types.AsyncJobRef` with ``jobId``.
        """
        body: Dict[str, Any] = {
            "simulationId": simulation_id,
            "trafficForecast": traffic_forecast,
            "testSteps": test_steps,
        }
        if webhook_url:
            body["webhookUrl"] = webhook_url
        resp = self._request("POST", "/api/predictions/validate", body=body)
        return _async_job_ref(resp["job"]["id"])

    def optimize_prediction_thresholds(
        self,
        simulation_id: str,
        traffic_forecast: Dict[str, Any],
        test_steps: int = 100,
        webhook_url: Optional[str] = None,
    ) -> AsyncJobRef:
        """Start an asynchronous autoscaling threshold optimization job.

        Finds optimal scale-out / scale-in thresholds for the given simulation
        against a traffic forecast and returns a job reference that can be polled
        or passed to :meth:`wait_for_prediction_job`.

        Args:
            simulation_id: ID of the simulation to optimize.
            traffic_forecast: Traffic forecast dict (see API docs for schema).
            test_steps: Number of simulation ticks to test (default 100).
            webhook_url: Optional HTTPS URL to receive completion callbacks.

        Returns:
            :class:`~cwm.types.AsyncJobRef` with ``jobId``.
        """
        body: Dict[str, Any] = {
            "simulationId": simulation_id,
            "trafficForecast": traffic_forecast,
            "testSteps": test_steps,
        }
        if webhook_url:
            body["webhookUrl"] = webhook_url
        resp = self._request("POST", "/api/predictions/optimize-thresholds", body=body)
        return _async_job_ref(resp["job"]["id"])

    def get_prediction_job(self, job_id: str) -> PredictionJob:
        """Poll the status of a prediction job."""
        return self._request("GET", f"/api/predictions/jobs/{job_id}")

    def get_prediction_results(self, job_id: str) -> PredictionJob:
        """Return the full results of a completed prediction job."""
        return self._request("GET", f"/api/predictions/jobs/{job_id}/results")

    def wait_for_prediction_job(
        self,
        job_id: str,
        poll_interval: float = 2.0,
        timeout: float = 300.0,
    ) -> PredictionJob:
        """Block until a prediction job reaches a terminal state and return the results.

        Polls ``GET /api/predictions/jobs/{job_id}`` every *poll_interval* seconds
        until ``status`` is ``"completed"`` or ``"failed"``.  Raises
        :class:`TimeoutError` if *timeout* seconds elapse without a terminal
        state, and :class:`CwmError` if the job itself reports a failure.

        Args:
            job_id: The prediction job ID returned by :meth:`validate_prediction`
                or :meth:`optimize_prediction_thresholds`.
            poll_interval: Seconds to wait between status checks (default 2).
            timeout: Maximum total seconds to wait before raising
                :class:`TimeoutError` (default 300).

        Returns:
            The completed :class:`~cwm.types.PredictionJob` with full results.

        Raises:
            TimeoutError: If the job does not finish within *timeout* seconds.
            CwmError: If the job finishes with ``status == "failed"``.
        """
        if not (isinstance(poll_interval, (int, float)) and poll_interval > 0):
            raise ValueError(f"poll_interval must be a positive number, got {poll_interval!r}")
        if not (isinstance(timeout, (int, float)) and timeout > 0):
            raise ValueError(f"timeout must be a positive number, got {timeout!r}")
        deadline = time.monotonic() + timeout
        while True:
            job = self.get_prediction_job(job_id)
            status = job["status"]
            if status == "completed":
                return self.get_prediction_results(job_id)
            if status in ("failed", "cancelled"):
                raise CwmError(0, f"Prediction job {job_id} ended with status '{status}': {job.get('error') or 'no details'}")
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"Prediction job {job_id} did not complete within {timeout}s "
                    f"(last status: {status!r})"
                )
            time.sleep(poll_interval)

    # ------------------------------------------------------------------ #
    # API Key Management                                                   #
    # ------------------------------------------------------------------ #

    def create_api_key(
        self,
        name: str,
        scopes: Optional[List[str]] = None,
        expires_at: Optional[str] = None,
    ) -> CreateApiKeyResult:
        """Create a new API key (requires ``admin`` scope).

        Args:
            name: Human-readable label for the key.
            scopes: List of scopes, e.g. ``["read", "write"]``.
            expires_at: ISO-8601 expiry datetime string.

        Returns:
            :class:`~cwm.types.CreateApiKeyResult` — save ``key`` immediately,
            it won't be returned again.
        """
        body: Dict[str, Any] = {
            "name": name,
            "scopes": scopes or ["read", "write"],
        }
        if expires_at:
            body["expiresAt"] = expires_at
        return self._request("POST", "/api/keys", body=body)

    def list_api_keys(self) -> List[ApiKey]:
        """List all API keys (requires ``admin`` scope)."""
        return self._request("GET", "/api/keys")

    def revoke_api_key(self, key_id: str) -> Dict[str, str]:
        """Revoke an API key by ID (requires ``admin`` scope).

        Returns a dict with ``message``.
        """
        return self._request("DELETE", f"/api/keys/{key_id}")

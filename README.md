# Cloud World Model — Python SDK

Install from GitHub:

```bash
pip install "git+https://github.com/canvascloudai/cwm-sdk.git"
```

## Quickstart

```python
from cwm import CloudWorldModel, CwmError, RlAction

client = CloudWorldModel(base_url="http://localhost:5000", api_key="cwm_your_key")

# Create a simulation
sim = client.create_simulation({
    "name": "My Cluster",
    "resources": [{"id": "web", "type": "compute", "name": "Web Server", "provider": "aws"}],
    "connections": [],
})
sim_id = sim["id"]

# Step the simulation
step = client.simulate_step(sim_id, traffic=500)
m = step["metrics"]
print(f"CPU: {m['cpuUsage']}%  Latency P95: {m['latencyP95']}ms")

# RL training loop
result = client.create_rl_environment(sim_id)
env_id = result["environment"]["id"]
for _ in range(100):
    action: RlAction = {"type": "scale_out", "parameters": {}}
    step_result = client.rl_step(env_id, action)
    if step_result["done"]:
        client.rl_reset(env_id)

# Chaos experiment
job = client.run_chaos(sim_id, scenario_id="zone_failure")
chaos = client.get_chaos_results(job["jobId"])
print(f"Resilience score: {chaos['resilienceScore']['overall']}")
```

## API Reference

| Method | Description |
|---|---|
| `create_simulation(spec)` | Create a virtual cloud environment |
| `get_simulation(id)` | Fetch simulation state |
| `list_simulations()` | List all simulations |
| `simulate_step(id, traffic, beginner_mode)` | Advance one tick; returns `{metrics, simulation, events}` |
| `create_rl_environment(sim_id, episode_config)` | Create Gym-compatible RL env; returns `{environment, observation}` |
| `rl_step(env_id, action)` | Action is `RlAction` dict with `type` and `parameters`; returns `{observation, reward, done, info}` |
| `rl_reset(env_id)` | Start a new episode |
| `list_chaos_scenarios()` | Browse built-in failure scenarios |
| `run_chaos(sim_id, scenario_id, ...)` | Start async chaos experiment; returns `{jobId}` |
| `get_chaos_job(job_id)` | Poll chaos job status |
| `get_chaos_results(job_id)` | Fetch resilience score + vulnerabilities |
| `explore_multicloud(workload, ...)` | Start multi-cloud strategy exploration; returns `{jobId}` |
| `get_multicloud_job(job_id)` | Poll exploration job status |
| `get_multicloud_results(job_id)` | Fetch ranked strategies |
| `create_api_key(name, scopes)` | Create an API key (admin scope required) |
| `list_api_keys()` | List all keys |
| `revoke_api_key(key_id)` | Revoke an API key |

## RL Action Types

Valid values for `action["type"]`: `adjust_threshold`, `scale_out`, `scale_in`, `add_resource`, `remove_resource`

## Error Handling

```python
from cwm import CwmError

try:
    action: RlAction = {"type": "scale_out", "parameters": {}}
    client.rl_step("bad-id", action)
except CwmError as e:
    print(e.status_code, e.message)
```

"""TypedDict models for Cloud World Model API responses."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
try:
    from typing import TypedDict, NotRequired
except ImportError:
    from typing_extensions import TypedDict, NotRequired


class ResourceLocation(TypedDict, total=False):
    regionKey: str
    zoneKey: str
    localityType: str
    providerLabel: str
    faultDomainKey: str


class ResourceCharacteristics(TypedDict, total=False):
    size: str
    maxThroughput: float
    maxConnections: int
    baseLatency: float
    costMultiplier: float
    autoscaling: bool
    nodeCount: int


class Resource(TypedDict, total=False):
    id: str
    type: str
    name: str
    provider: str
    x: float
    y: float
    status: str
    cpuUsage: float
    characteristics: ResourceCharacteristics
    location: ResourceLocation
    metadata: Dict[str, Any]


class Connection(TypedDict, total=False):
    id: str
    sourceId: str
    targetId: str
    label: str


class AutoscalingConfig(TypedDict, total=False):
    scaleOutCpuThreshold: float
    scaleInCpuThreshold: float
    scaleOutThroughputThreshold: float
    scaleInThroughputThreshold: float
    scaleOutLatencyThreshold: float
    cooldownSeconds: int
    minInstances: int
    maxInstances: int


class Simulation(TypedDict, total=False):
    id: str
    name: str
    description: str
    resources: List[Resource]
    connections: List[Connection]
    currentTime: float
    traffic: float
    isRunning: bool
    playbackSpeed: float
    lastCostPerHour: float
    autoscalingConfig: AutoscalingConfig
    apiKeyId: str
    createdAt: str
    updatedAt: str


class Metrics(TypedDict, total=False):
    simulationId: str
    timestamp: float
    latencyP50: float
    latencyP95: float
    latencyP99: float
    cpuUsage: float
    memoryUsage: float
    throughput: float
    errorRate: float
    costPerHour: float
    cacheHitRate: float
    queueDepth: float
    k8sNodeUtilization: float


class SimulateStepResult(TypedDict):
    metrics: Metrics
    simulation: Simulation
    events: List[Dict[str, Any]]


class RlEpisodeConfig(TypedDict, total=False):
    maxSteps: int
    targetTrafficPattern: str
    initialTraffic: float
    targetSLA: Dict[str, float]
    costBudgetPerHour: float
    enableFailures: bool
    scenarioId: str


class RlEnvironment(TypedDict, total=False):
    id: str
    simulationId: str
    episodeConfig: RlEpisodeConfig
    currentStep: int
    totalReward: float
    isActive: bool
    apiKeyId: str
    createdAt: str
    updatedAt: str


class RlRewardComponents(TypedDict):
    performance: float
    cost: float
    stability: float
    sla: float


class RlRewardMetrics(TypedDict):
    avgLatency: float
    errorRate: float
    costPerHour: float
    slaViolations: float


class RlReward(TypedDict):
    total: float
    components: RlRewardComponents
    metrics: RlRewardMetrics


class RlStepResult(TypedDict):
    observation: Dict[str, Any]
    reward: RlReward
    done: bool
    info: Dict[str, Any]


class CreateRlEnvironmentResult(TypedDict):
    environment: RlEnvironment
    observation: Dict[str, Any]


class ResilienceBreakdown(TypedDict):
    recovery: float
    availability: float
    dataIntegrity: float
    gracefulDegradation: float


class ResilienceMetrics(TypedDict):
    recoveryTimeSeconds: float
    availabilityPercent: float
    dataLossIncidents: int
    gracefulDegradationScore: float
    meanTimeToRecovery: float
    errorRateDuringChaos: float


class ResilienceScore(TypedDict):
    overall: float
    breakdown: ResilienceBreakdown
    metrics: ResilienceMetrics
    grade: str


class ChaosJob(TypedDict, total=False):
    id: str
    status: str
    baseSimulationId: str
    scenarioId: str
    resilienceScore: ResilienceScore
    vulnerabilities: List[Dict[str, Any]]
    recommendations: List[str]
    timeline: List[Dict[str, Any]]
    createdAt: str
    completedAt: str
    error: str


class MultiCloudJob(TypedDict, total=False):
    id: str
    status: str
    workloadProfile: Dict[str, Any]
    topStrategies: List[Dict[str, Any]]
    allStrategies: List[Dict[str, Any]]
    comparisonReport: str
    progress: float
    createdAt: str
    updatedAt: str
    completedAt: str
    error: str


class ApiKey(TypedDict, total=False):
    id: str
    name: str
    keyPrefix: str
    scopes: List[str]
    rateLimit: int
    isActive: bool
    createdAt: str
    expiresAt: str
    lastUsedAt: str
    userId: str


class CreateApiKeyResult(ApiKey, total=False):
    key: str
    message: str


class RlAction(TypedDict, total=False):
    type: str
    parameters: Dict[str, Any]


class WorkloadProfile(TypedDict, total=False):
    computeInstances: int
    databaseInstances: int
    storageGB: int
    trafficRPS: int
    latencyRequirementMs: int
    primaryRegion: str
    secondaryRegions: List[str]
    requiresMultiRegion: bool
    dataResidencyRequirements: List[str]


class PredictionJob(TypedDict, total=False):
    id: str
    type: str
    status: str
    baseSimulationId: str
    validationResult: Dict[str, Any]
    thresholdTests: List[Dict[str, Any]]
    bestThresholds: Dict[str, Any]
    recommendations: List[Dict[str, Any]]
    trafficForecast: Dict[str, Any]
    createdAt: str
    completedAt: str
    error: str


class AsyncJobRef(TypedDict):
    jobId: str

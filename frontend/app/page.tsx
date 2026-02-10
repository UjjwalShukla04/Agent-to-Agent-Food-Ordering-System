"use client";

import { useState, useEffect, useRef } from "react";

interface Message {
  sender: string;
  content: string;
  type: "user" | "assistant" | "system";
  payload?: any;
}

interface DecisionResult {
  decision: string;
  reason: string;
  violated_constraints?: string[];
  available_alternatives?: string[];
  suggested_next_actions?: string[];
}

interface StateResponse {
  messages: Message[];
  logs: string[];
  active_agent: string;
  workflow_state: string; // Add workflow state
  step_count: number;
  is_active: boolean;
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [logs, setLogs] = useState<string[]>([]);
  const [activeAgent, setActiveAgent] = useState<string>("init");
  const [workflowState, setWorkflowState] = useState<string>("IDLE"); // State for workflow
  const [loading, setLoading] = useState(false);

  // Configuration State
  const [customerName, setCustomerName] = useState("Alice");
  const [apiKey, setApiKey] = useState("");
  const [isConfigured, setIsConfigured] = useState(false);

  // Structured Preferences
  const [categories, setCategories] = useState<string[]>(["Pizza", "Drinks"]);
  const [dietary, setDietary] = useState<string[]>([]);
  const [budget, setBudget] = useState<string>("50");
  const [alcoholAllowed, setAlcoholAllowed] = useState(true);
  const [lastUpdateTime, setLastUpdateTime] = useState<string>("");

  const availableCategories = [
    "Veg",
    "Non-Veg",
    "Pizza",
    "Pasta",
    "Burger",
    "Drinks",
  ];
  const availableDietary = ["Gluten-free", "Vegan", "Nut-free"];

  const logsEndRef = useRef<HTMLDivElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    setLastUpdateTime(new Date().toLocaleTimeString());
  }, [messages, logs, workflowState]);

  const API_URL = "http://localhost:8000/api";

  const startSimulation = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/init`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          customer_name: customerName,
          preferences: {
            categories: categories,
            dietary_restrictions: dietary,
            budget: parseFloat(budget) || null,
            alcohol_allowed: alcoholAllowed,
          },
          api_key: apiKey || null,
        }),
      });
      const data = await res.json();
      setActiveAgent(data.active_agent);
      setWorkflowState(data.workflow_state || "IDLE"); // Update workflow state
      setIsConfigured(true);
      await fetchState();
    } catch (error) {
      console.error("Error starting simulation:", error);
      alert("Failed to connect to API. Is the backend running?");
    }
    setLoading(false);
  };

  const fetchState = async () => {
    try {
      const res = await fetch(`${API_URL}/state`);
      const data: StateResponse = await res.json();
      setMessages(data.messages);
      setLogs(data.logs || []);
      setActiveAgent(data.active_agent);
      setWorkflowState(data.workflow_state || "IDLE"); // Update workflow state
    } catch (error) {
      console.error("Error fetching state:", error);
    }
  };

  const nextStep = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/step`, { method: "POST" });
      const data = await res.json();
      if (data.messages) {
        setMessages(data.messages);
        setLogs(data.logs || []);
        setActiveAgent(data.active_agent);
        setWorkflowState(data.workflow_state || "IDLE"); // Update workflow state
      } else {
        await fetchState();
      }
    } catch (error) {
      console.error("Error executing step:", error);
    }
    setLoading(false);
  };

  const toggleSelection = (
    list: string[],
    setList: (l: string[]) => void,
    item: string,
  ) => {
    if (list.includes(item)) {
      setList(list.filter((i) => i !== item));
    } else {
      setList([...list, item]);
    }
  };

  // Determine outcome based on logs or messages
  const getLastDecision = (): DecisionResult | null => {
    // Look for decision result in message payloads
    for (let i = messages.length - 1; i >= 0; i--) {
      if (messages[i].payload && messages[i].payload.decision_result) {
        return messages[i].payload.decision_result as DecisionResult;
      }
    }
    return null;
  };

  const getLastOutcome = () => {
    if (logs.length === 0) return "Waiting to start...";
    const lastLog = logs[logs.length - 1];
    if (lastLog.includes("Order confirmed")) return "✅ Order Confirmed";
    if (lastLog.includes("Rejecting order")) return "❌ Order Rejected";
    if (lastLog.includes("Food is here")) return "🛵 Delivered";
    return "Thinking...";
  };

  const getWorkflowBadgeColor = (state: string) => {
    switch (state) {
      case "IDLE":
        return "bg-gray-200 text-gray-700";
      case "MENU_SHOWN":
        return "bg-blue-100 text-blue-700";
      case "ORDER_PENDING":
        return "bg-yellow-100 text-yellow-700";
      case "ORDER_CONFIRMED":
        return "bg-green-100 text-green-700";
      case "DELIVERY_ASSIGNED":
        return "bg-purple-100 text-purple-700";
      case "COMPLETED":
        return "bg-green-600 text-white";
      default:
        return "bg-gray-100 text-gray-500";
    }
  };

  return (
    <main className="flex min-h-screen flex-col bg-gray-50 text-gray-900 font-sans relative overflow-hidden">
      {/* Background Agent Architecture Diagram */}
      <div className="absolute inset-0 z-0 pointer-events-none overflow-hidden flex items-center justify-center opacity-[0.04] blur-[1px] select-none">
        <svg
          width="100%"
          height="100%"
          viewBox="0 0 1200 600"
          xmlns="http://www.w3.org/2000/svg"
          className="w-full h-full text-gray-900"
        >
          <defs>
            <marker
              id="arrowhead"
              markerWidth="10"
              markerHeight="7"
              refX="9"
              refY="3.5"
              orient="auto"
            >
              <polygon points="0 0, 10 3.5, 0 7" fill="currentColor" />
            </marker>
          </defs>

          {/* User Node */}
          <g transform="translate(150, 300)">
            <circle
              cx="0"
              cy="0"
              r="60"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            />
            <text
              x="0"
              y="5"
              textAnchor="middle"
              fontSize="14"
              fill="currentColor"
              fontWeight="bold"
            >
              USER
            </text>
          </g>

          {/* Ordering Agent Node */}
          <g transform="translate(450, 300)">
            <rect
              x="-80"
              y="-40"
              width="160"
              height="80"
              rx="10"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            />
            <text
              x="0"
              y="5"
              textAnchor="middle"
              fontSize="14"
              fill="currentColor"
              fontWeight="bold"
            >
              ORDERING
            </text>
            <text
              x="0"
              y="25"
              textAnchor="middle"
              fontSize="14"
              fill="currentColor"
              fontWeight="bold"
            >
              AGENT
            </text>
          </g>

          {/* Restaurant Agent Node */}
          <g transform="translate(750, 300)">
            <rect
              x="-80"
              y="-40"
              width="160"
              height="80"
              rx="10"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            />
            <text
              x="0"
              y="5"
              textAnchor="middle"
              fontSize="14"
              fill="currentColor"
              fontWeight="bold"
            >
              RESTAURANT
            </text>
            <text
              x="0"
              y="25"
              textAnchor="middle"
              fontSize="14"
              fill="currentColor"
              fontWeight="bold"
            >
              AGENT
            </text>
          </g>

          {/* Delivery Agent Node */}
          <g transform="translate(1050, 300)">
            <rect
              x="-80"
              y="-40"
              width="160"
              height="80"
              rx="10"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            />
            <text
              x="0"
              y="5"
              textAnchor="middle"
              fontSize="14"
              fill="currentColor"
              fontWeight="bold"
            >
              DELIVERY
            </text>
            <text
              x="0"
              y="25"
              textAnchor="middle"
              fontSize="14"
              fill="currentColor"
              fontWeight="bold"
            >
              AGENT
            </text>
          </g>

          {/* Arrows */}
          <line
            x1="210"
            y1="300"
            x2="370"
            y2="300"
            stroke="currentColor"
            strokeWidth="2"
            markerEnd="url(#arrowhead)"
          />
          <line
            x1="530"
            y1="300"
            x2="670"
            y2="300"
            stroke="currentColor"
            strokeWidth="2"
            markerEnd="url(#arrowhead)"
          />
          <line
            x1="830"
            y1="300"
            x2="970"
            y2="300"
            stroke="currentColor"
            strokeWidth="2"
            markerEnd="url(#arrowhead)"
          />
        </svg>
      </div>

      {/* Header */}
      <header className="bg-white border-b px-8 py-4 flex items-center justify-between shadow-sm sticky top-0 z-10">
        <div className="flex items-center gap-4">
          <h1 className="text-2xl font-bold text-blue-700 flex items-center gap-2">
            🤖 A2A Food Ordering
          </h1>
          <div
            className={`px-3 py-1 rounded-full text-sm font-bold tracking-wide border ${getWorkflowBadgeColor(workflowState)}`}
          >
            State: {workflowState}
          </div>
        </div>
        <div className="flex items-center gap-4">
          {isConfigured && activeAgent !== "done" && (
            <button
              onClick={nextStep}
              disabled={loading}
              className="px-4 py-2 bg-green-600 text-white font-medium rounded-lg hover:bg-green-700 disabled:opacity-50 transition shadow-sm"
            >
              {loading ? "Processing..." : "Advance Agent Cycle ➡️"}
            </button>
          )}
          <span
            className={`px-3 py-1 rounded-full text-xs font-semibold uppercase tracking-wide text-white ${
              activeAgent === "done"
                ? "bg-gray-500"
                : "bg-green-500 animate-pulse"
            }`}
          >
            {activeAgent}
          </span>
        </div>
      </header>

      <div className="relative z-10 flex-grow p-6 grid grid-cols-1 lg:grid-cols-12 gap-6 max-w-[1600px] mx-auto w-full lg:h-[calc(100vh-80px)] h-auto">
        {/* Layer 1: User Intent Panel (Left) */}
        <div className="lg:col-span-3 flex flex-col gap-6 lg:h-full min-h-0">
          <div className="bg-white p-5 rounded-xl shadow-sm border border-gray-200 h-full overflow-y-auto">
            <h2 className="text-lg font-bold mb-4 text-gray-800 border-b pb-2">
              1. User Intent
            </h2>
            <div className="space-y-5">
              {/* Intent Type (Mock) */}
              <div>
                <label className="block text-xs font-semibold text-gray-500 uppercase mb-2">
                  Goal
                </label>
                <select
                  className="w-full p-2 border rounded-md bg-gray-50 text-sm"
                  disabled
                >
                  <option>Order Food</option>
                  <option>Browse Menu</option>
                </select>
              </div>

              {/* Customer Info */}
              <div>
                <label className="block text-xs font-semibold text-gray-500 uppercase mb-2">
                  Customer
                </label>
                <input
                  type="text"
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                  className="w-full p-2 border rounded-md text-sm"
                  disabled={isConfigured || workflowState !== "IDLE"}
                />
              </div>

              {/* Constraints */}
              <div>
                <label className="block text-xs font-semibold text-gray-500 uppercase mb-2">
                  Constraints
                </label>

                <div className="space-y-3">
                  {/* Categories */}
                  <div>
                    <span className="text-xs text-gray-600 block mb-1">
                      Categories
                    </span>
                    <div className="flex flex-wrap gap-2">
                      {availableCategories.map((cat) => (
                        <button
                          key={cat}
                          onClick={() =>
                            toggleSelection(categories, setCategories, cat)
                          }
                          disabled={isConfigured || workflowState !== "IDLE"}
                          className={`px-2 py-1 text-xs rounded-md border ${
                            categories.includes(cat)
                              ? "bg-blue-100 border-blue-300 text-blue-700"
                              : "bg-gray-50 border-gray-200 text-gray-600 hover:bg-gray-100"
                          }`}
                        >
                          {cat}
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Budget */}
                  <div>
                    <span className="text-xs text-gray-600 block mb-1">
                      Budget ($)
                    </span>
                    <input
                      type="number"
                      value={budget}
                      onChange={(e) => setBudget(e.target.value)}
                      className="w-full p-2 border rounded-md text-sm"
                      disabled={isConfigured || workflowState !== "IDLE"}
                    />
                  </div>

                  {/* Alcohol */}
                  <label className="flex items-center space-x-2 text-sm">
                    <input
                      type="checkbox"
                      checked={alcoholAllowed}
                      onChange={(e) => setAlcoholAllowed(e.target.checked)}
                      disabled={isConfigured || workflowState !== "IDLE"}
                      className="rounded text-blue-600"
                    />
                    <span className="text-gray-700">Alcohol Allowed</span>
                  </label>
                </div>
              </div>

              {/* API Key */}
              <div className="pt-4 border-t">
                <label className="block text-xs font-semibold text-gray-500 uppercase mb-2">
                  OpenAI API Key
                </label>
                <input
                  type="password"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  className="w-full p-2 border rounded-md text-xs"
                  placeholder="sk-..."
                  disabled={isConfigured || workflowState !== "IDLE"}
                />
              </div>

              <button
                onClick={startSimulation}
                disabled={loading}
                className="w-full bg-blue-600 text-white py-2 rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:bg-gray-300 transition font-medium"
              >
                {isConfigured ? "Reset System State" : "Start System"}
              </button>
            </div>
          </div>
        </div>

        {/* Layer 2: Agent Reasoning Panel (Middle) */}
        <div className="lg:col-span-6 flex flex-col gap-6 lg:h-full h-[600px] min-h-0">
          {/* Top: Reasoning Logs */}
          <div className="flex-1 min-h-0 bg-gray-900 text-green-400 p-5 rounded-xl shadow-sm border border-gray-800 overflow-hidden flex flex-col">
            <h2 className="text-lg font-bold mb-2 text-gray-100 flex items-center gap-2 border-b border-gray-700 pb-2">
              <span>2. Agent Reasoning</span>
              <span className="text-xs font-normal text-gray-500 bg-gray-800 px-2 py-0.5 rounded">
                READ-ONLY
              </span>
            </h2>
            <div className="flex-1 overflow-y-auto font-mono text-xs space-y-1 p-2">
              {logs.length === 0 ? (
                <span className="text-gray-600 italic">
                  Waiting for agents to think...
                </span>
              ) : (
                logs.map((log, idx) => (
                  <div key={idx} className="break-words">
                    <span className="opacity-50 mr-2">{`>`}</span>
                    {log}
                  </div>
                ))
              )}
              <div ref={logsEndRef} />
            </div>
          </div>

          {/* Bottom: Chat / Interaction */}
          <div className="flex-1 min-h-0 bg-white p-5 rounded-xl shadow-sm border border-gray-200 overflow-hidden flex flex-col">
            <h2 className="text-sm font-bold text-gray-500 uppercase mb-2">
              Agent Orchestration
            </h2>
            <div className="flex-1 overflow-y-auto space-y-3 pr-2">
              {messages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`flex ${msg.sender === customerName ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[90%] p-2 rounded-lg text-sm ${
                      msg.sender === customerName
                        ? "bg-blue-50 text-blue-900 border border-blue-100"
                        : "bg-gray-50 text-gray-900 border border-gray-100"
                    }`}
                  >
                    <span className="font-bold text-xs block opacity-70 mb-1">
                      {msg.sender}
                    </span>
                    {msg.content}
                  </div>
                </div>
              ))}
              <div ref={messagesEndRef} />
            </div>
          </div>
        </div>

        {/* Layer 3: Action Outcome Panel (Right) */}
        <div className="lg:col-span-3 flex flex-col gap-6 lg:h-full min-h-0">
          <div className="bg-white p-5 rounded-xl shadow-sm border border-gray-200 h-fit">
            <h2 className="text-lg font-bold mb-4 text-gray-800 border-b pb-2">
              3. Action Outcome
            </h2>

            {getLastDecision() ? (
              <div className="space-y-4">
                <div
                  className={`rounded-lg p-4 border text-center ${getLastDecision()?.decision === "ACCEPTED" ? "bg-green-50 border-green-200" : "bg-red-50 border-red-200"}`}
                >
                  <div className="text-2xl mb-1">
                    {getLastDecision()?.decision === "ACCEPTED" ? "✅" : "❌"}
                  </div>
                  <div
                    className={`text-lg font-bold ${getLastDecision()?.decision === "ACCEPTED" ? "text-green-800" : "text-red-800"}`}
                  >
                    {getLastDecision()?.decision}
                  </div>
                  <div className="text-sm text-gray-600 mt-1 italic">
                    "{getLastDecision()?.reason}"
                  </div>
                </div>

                {getLastDecision()?.decision === "REJECTED" && (
                  <div className="text-sm space-y-4 mt-4 text-left">
                    {/* Reason */}
                    <div>
                      <span className="font-bold text-gray-800 block mb-1">
                        Reason:
                      </span>
                      <p className="text-gray-700">
                        {getLastDecision()?.reason ||
                          "No items match your constraints."}
                      </p>
                    </div>

                    {/* What you can do next */}
                    <div>
                      <span className="font-bold text-gray-800 block mb-2">
                        What you can do next:
                      </span>
                      <ul className="space-y-2">
                        {getLastDecision()?.suggested_next_actions?.map(
                          (action, i) => (
                            <li
                              key={i}
                              className="flex items-start gap-2 text-gray-700 bg-gray-50 p-2 rounded border border-gray-100"
                            >
                              <span className="text-blue-500 mt-0.5">•</span>
                              <span>{action}</span>
                            </li>
                          ),
                        )}
                        {!getLastDecision()?.suggested_next_actions?.length && (
                          <li className="text-gray-500 italic">
                            No specific actions suggested.
                          </li>
                        )}
                      </ul>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="bg-gray-50 rounded-lg p-4 border border-gray-100 text-center min-h-[150px] flex flex-col items-center justify-center">
                <div className="text-4xl mb-3">
                  {getLastOutcome().includes("Confirmed")
                    ? "✅"
                    : getLastOutcome().includes("Rejected")
                      ? "❌"
                      : getLastOutcome().includes("Delivered")
                        ? "🛵"
                        : "⏳"}
                </div>
                <div className="text-lg font-semibold text-gray-800">
                  {getLastOutcome()}
                </div>
                <div className="text-xs text-gray-500 mt-2">
                  Last update: {lastUpdateTime}
                </div>
              </div>
            )}

            {/* Order Details Summary (Mock/Derived) */}
            {logs.some((l) => l.includes("Order") && l.includes("created")) && (
              <div className="mt-4 pt-4 border-t">
                <h3 className="text-xs font-bold text-gray-500 uppercase mb-2">
                  Transaction Details
                </h3>
                <div className="text-sm text-gray-700 bg-yellow-50 p-3 rounded border border-yellow-100">
                  Transaction processing...
                  <br />
                  <span className="font-bold">Status:</span>{" "}
                  {activeAgent === "done" ? "Completed" : "In Progress"}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </main>
  );
}

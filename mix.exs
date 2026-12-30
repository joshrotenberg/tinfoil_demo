defmodule TinfoilDemo.MixProject do
  use Mix.Project

  def project do
    [
      app: :tinfoil_demo,
      version: "0.11.1-cache-rehearsal.1",
      elixir: "~> 1.19",
      start_permanent: Mix.env() == :prod,
      deps: deps(),
      aliases: aliases(),
      tinfoil: [
        targets: [
          :darwin_arm64,
          :darwin_x86_64,
          :linux_x86_64,
          :linux_arm64,
          :windows_x86_64
        ],
        start: [entry: TinfoilDemo.CLI],
        attestations: false,
        extra_artifacts: [
          "LICENSE",
          %{source: "README.md", dest: "share/doc/tinfoil_demo/README.md"}
        ],
        installer: [enabled: true],
        ci: [elixir_version: "1.19", otp_version: "28", verify: "scripts/verify_tag_rehearsal.sh"]
      ]
    ]
  end

  def cli do
    [preferred_envs: [quality: :test]]
  end

  def application do
    [
      extra_applications: [:logger]
    ]
  end

  defp deps do
    [
      {:cheer, "~> 0.1"},
      {:credo, "~> 1.7", only: [:dev, :test], runtime: false},
      {:tinfoil,
       github: "joshrotenberg/tinfoil",
       ref: "9e2bd01d2fd5e32d31f5e744cafcade97bb55aa9",
       runtime: false}
    ]
  end

  # `mix quality` is the gate: CI runs it, and so should you before a push.
  defp aliases do
    [
      quality: [
        "hex.audit",
        "deps.unlock --check-unused",
        "format --check-formatted",
        "compile --warnings-as-errors",
        "credo --strict",
        "test --warnings-as-errors"
      ]
    ]
  end
end

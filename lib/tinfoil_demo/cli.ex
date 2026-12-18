defmodule TinfoilDemo.CLI do
  @moduledoc """
  Entry point. The packed executable calls `main/1` with the user's
  arguments (`start: [entry: TinfoilDemo.CLI]` in the tinfoil config).
  `run/1` dispatches the cheer command tree and is what the tests call.
  """

  def main(argv) do
    run(argv)
  end

  def run(argv) do
    Cheer.run(TinfoilDemo.CLI.Root, argv, prog: "tinfoil_demo")
  end
end

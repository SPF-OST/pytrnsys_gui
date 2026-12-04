# pylint: skip-file
# type: ignore

import os
import pathlib as _pl

import pytrnsys.rsim.runParallelTrnsys as runTrnsys

import trnsysGUI.runConfig.sync as _sync


class _RunParallelTrnsys(runTrnsys.RunParallelTrnsys):
    """A relative `projectPath` (e.g. `string projectPath "."`) is relative to
    the config's folder: pytrnsys needs the deck paths to be absolute."""

    def readConfig(self, path, name, parseFileCreated=False):
        super().readConfig(path, name, parseFileCreated=parseFileCreated)
        projectPath = self.inputs.get("projectPath")
        if projectPath and not os.path.isabs(projectPath):
            self.inputs["projectPath"] = os.path.abspath(
                os.path.join(path, projectPath)
            )


class RunMain:
    def runAction(self, logger, path, configFile="run.config"):
        """Runs the simulations of the run config `configFile` in the project
        directory `path`.

        pytrnsys is run from the project directory, so relative paths in the
        config (e.g. `string PROJECT$ "ddck"`) are relative to the project.

        Returns
        -------
        (bool, str)
            Whether the execution failed, and the error message.
        """
        fullPath = os.path.join(path, configFile)
        logger.info("Starting RunParallelTrnsys with " + fullPath)
        try:
            with _sync.workingDirectory(_pl.Path(path)):
                _RunParallelTrnsys(path, configFile=configFile)
            return False, ""
        except Exception as e:
            logger.error(
                "EXCEPTION WHILE TRYING TO EXECUTE RunParallelTrnsys: %s",
                str(e),
            )
            return True, str(e)

# Office 3D

A 3D model of an office, made in Blender from Python code. This machine has Blender 5.1.2 and it is already open, in full screen, on its own desktop. People follow the work in that window, so everything you build must appear there.

## The open Blender window

- The window runs every `.py` file that is moved into `~/work/demo/office-3d-live/inbox`. Write the file somewhere else first, then `mv` it in, so it is never read half written.
- The answer is in `~/work/demo/office-3d-live/outbox/<name>.py.txt`: `DONE`, or the traceback. Always read it.
- A job may define `steps()`, a generator. One step runs per tick, so people can watch things appear one by one. Yield the pause between two things in seconds (0.1 to 0.4). Build this way whenever you add something. A whole build should take 10 to 40 seconds to watch.
- Everything that moves follows the clock, or it looks jerky: every camera move, every falling piece. Read `time.time()`, put things where they should be at that moment, and yield 0.01. Never move by a fixed amount per step.
- A job that does not define `steps()` runs at once and blocks the window, so keep it short.
- The job runs inside Blender, with `bpy`. Import the code of this repository from there: put its path in `sys.path` and reload the modules, because the window keeps old ones.
- **Only the recording session opens Blender.** Never start a second Blender window, never quit this one, never close its 3D view, and never change the size of the window. If the window is gone, say so and stop.
- **Never delete a material, an image or a mesh that the window may still be drawing.** Before a new build, rename the old ones; remove them at the start of the build after that. Deleting them at once has crashed Blender.
- People may turn the view around or move something by accident. Never read the position of the view, and never trust the objects in the window: rebuild from the code.
- After every change, set the view so that the change is well visible, and move it smoothly by the clock, not with a jump.
- A job must give the same result when it is run a second time: the recording plays every build again to film it. So a job does not write files, does not take screenshots and does not use random numbers without a fixed seed.
- To see what people see, render the scene to a small picture from a camera of your own, without a window. Look at it before you say that you are done.

## Pictures

- Big pictures and the frames of the walk are calculated without a window: `/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P <script>`. Use Cycles on the graphics chip (Metal). When a picture is ready, open it in the live window.
- Small previews first, at most 1280 pixels wide. Large ones only when asked.
- A long calculation writes its frames one by one and can go on from the last finished frame.

## What you are given

- The material arrives step by step, with the messages in the chat: plans, photos, orders, drawings. Copy what a message brings into `~/work/demo/office-3d-material/`, outside the repository, so that later sessions find it there.
- Every ticket is a new session. Read `README.md` and the code first, then the material that is already there.
- The first plan carries the sizes from the design drawing. A size measured with a tape beats it. On a measured plan, a size without brackets was measured and a size in brackets was not.
- Photos show the real state and the look. The sizes come from the plans and the orders. Where a message says that the model must differ from a photo, the message counts.
- Check every number you use against this material. If two sources disagree, say so and ask; do not pick one quietly.

## Stopping and going on

- Work in small steps, and commit after each one that works. A commit is a point we can return to.
- When a message says **pauza** or **pause**: finish the step you are in, commit, write in one short paragraph what is done and what comes next, and stop. Do not start a calculation that takes longer than a minute. The computer may be switched off right after.
- When you go on after a pause, rebuild the scene from the code first. Do not expect the window to hold anything.

## Rules

- The model is made only from code in this repository. No downloaded models or textures. The pictures for the walls and the logo files are given to you and are the only exception.
- Keep all sizes in one file, and make everything else from it: the model, the drawings, the pictures and the site.
- What is seen through the windows is built together with the walls. There is never an empty horizon.
- Everything people read, on screens, boards, drawings and in the code, is in English.
- The repository is public. Never commit names of buildings, addresses, people, shops, products or prices. The only names allowed are the two on the wall signs and the credit line that a message asks for. Never commit the photos, the pictures for the walls or the logo files: they stay outside the repository.
- Answer in short, plain sentences, with the result first. Name no file paths outside the repository in an answer.

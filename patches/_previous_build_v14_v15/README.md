# Previous build of the two menu packages

These two folders are the packages as they were before the injected code was moved out of the
end-of-image area (see `..\README.md`). They produce the earlier images ("v14" and "v15"):

| Package | ASV output | For Her output |
|---|---|---|
| `Full iVAPS+AutoEPAP` (base image to menu image) | `7d6839e1b65b1b545c75714de7659bf5fff7c842` | `53d5671ccba5db13b8ccde93d5c93e532790c697` |
| `Learn Targets` (menu image to Learn Targets image) | `b46cc8bf2a4248c0deda724f6b2a66b94587687e` | `593e1a141bd6a01eaf52887844a2a10e74a232a6` |

They are kept because the earlier Learn Targets image is the one the owner ran on a device. The code
is the same as in the present packages; only its place in flash differs, and with it the encodings
of the branches that reach it. In these builds the injected blocks lie inside payload slots of the
airbreak-plus build (`0x080FD530`-`0x080FDB7F` and `0x080FF5D0`-`0x080FFB33`); the present packages
avoid that. Each folder's own `README.md` describes it as it was.

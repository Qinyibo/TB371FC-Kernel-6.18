# TB371FC S5K4H7 rear camera base color
- 24 physical chart patches, all unclipped, from one indoor illuminant; nominal sRGB values use the same reference as front. Not multi-illuminant calibration. Separate gray face not needed.
- GRBG MIPI RAW10, 3264 x 2448, stride 4080, Bayer code 0x300a. Third consecutive frame; patch centers in the native sensor coordinate space. Each patch sampled 493 Bayer cells. Black/white 64/1023 as in the ISP.
- Run fit_rear.py from this directory to reproduce results from the 24 aggregate statistics. White balance from 4 neutral patches. Measured same-capture cross-validation chroma RMSE 0.604 to 0.388, not an independent physical validation.
- Calibration uses the common ISP output for photos and video. Scoped to rear only. Verified native Aperture preview, and two valid JPEG plus 40 software AVC frames per Camera2 run at 640x480 with no capture errors. No RAW frame, photo, video, or audio in Git.
- APK verification was temporary; tested camera library SHA256 acfce987698c253f4a9e47c8a498862061c412e5ac6dfb42412579aa97a024eb, loaded in RAM only over the existing rear AF nohunt version.

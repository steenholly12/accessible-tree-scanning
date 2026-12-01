# lidR cross-check, part 1: Kara Davis's Ouster CHM route (5a_ouster_las_to_chm.ipynb, later cell) on one leveled walk.
#
# WHY: our Ouster heights come from a numpy ground filter (2nd percentile of Z per 1 m cell; 01_ouster_drone_registration).
# Kara's lidR route uses a cloth-simulation ground (CSF) + TIN DTM. If the two grounds differ, every Ouster height
# differs by that amount, so this checks whether our port, rather than the sensor, drives the Ouster height result.
#
# Steps (all lidR defaults except where Kara set them): 20 m circle about the median XY; single-return fix and
# duplicate filter (Ouster); CSF cloth 0.5 m, class threshold 0.2 m; TIN DTM 0.5 m; normalize; keep 0-8 m (our HMAX);
# CHM 0.5 m with p2r(0) (= our max-height raster) and p2r(0.2) (Kara's default); treetops lmf ws 5 m, hmin 1.5 m.
#
# USAGE: Rscript lidr_chm.R <leveled.las> <out_dir>      (R >= 4.6 with lidR, terra, RCSF in the user library)
suppressPackageStartupMessages({ library(lidR); library(terra) })
options(lidR.progress = FALSE)
args <- commandArgs(TRUE); f <- args[1]; out <- args[2]
dir.create(out, recursive = TRUE, showWarnings = FALSE)

las <- suppressWarnings(readTLSLAS(f))
xc <- median(las$X); yc <- median(las$Y)
las <- clip_circle(las, xc, yc, 20)
las$ReturnNumber <- 1L; las$NumberOfReturns <- 1L
las <- filter_duplicates(las)
las <- classify_ground(las, csf(cloth_resolution = 0.5, class_threshold = 0.2))
dtm <- rasterize_terrain(las, res = 0.5, tin())
nlas <- filter_poi(normalize_height(las, dtm), Z >= 0, Z <= 8)

tmpl <- rast(ext(floor(xc - 20), floor(xc - 20) + 40, floor(yc - 20), floor(yc - 20) + 40), resolution = 0.5)
stack <- c(rasterize_canopy(nlas, res = tmpl, p2r(0.2)), rasterize_canopy(nlas, res = tmpl, p2r(0)), resample(dtm, tmpl))
names(stack) <- c("chm_p2r02", "chm_p2r0", "dtm")
writeRaster(stack, file.path(out, "lidr_stack.tif"), overwrite = TRUE)

ttops <- locate_trees(stack$chm_p2r02, lmf(ws = 5, hmin = 1.5))
xy <- sf::st_coordinates(ttops)
write.csv(data.frame(x = xy[, 1], y = xy[, 2], h = ttops$Z), file.path(out, "lidr_treetops.csv"), row.names = FALSE)
writeLines(sprintf('{"las": "%s", "centre": [%.3f, %.3f], "x0": %d, "y1": %d, "res": 0.5, "n": 80, "n_treetops": %d}',
                   gsub("\\\\", "/", f), xc, yc, floor(xc - 20), floor(yc - 20) + 40, nrow(ttops)),
           file.path(out, "lidr_meta.json"))
cat("done:", nrow(ttops), "treetops\n")

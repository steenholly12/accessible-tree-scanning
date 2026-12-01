suppressPackageStartupMessages({library(terra)})
chm <- rast("<SHARED_DATA>/GitHub_Repository/Rasters/arb_chm_0.25m_clipped.tif")
sm  <- focal(chm, w=matrix(1,5,5), fun=median, na.rm=TRUE)
t <- read.csv("<TEMP_FILE>")
fz <- read.csv("<REPO>/00_cross_site/results/0_setup/field_trees_arboretum_frozen.csv")
t <- merge(t, fz[,c("label","x_as_logged","y_as_logged")], by="label")
pick <- function(r_, x,y,r,gt,mode){ w <- crop(r_, ext(x-r,x+r,y-r,y+r)); cc<-xyFromCell(w,1:ncell(w)); v<-values(w)[,1]
  d<-sqrt((cc[,1]-x)^2+(cc[,2]-y)^2); ok<-which(d<=r & !is.na(v)); if(!length(ok)) return(NA)
  if(mode=="max") max(v[ok]) else v[ok][which.min(abs(v[ok]-gt))] }
res <- list()
for (src in c("raw","smooth")) for (r in c(1.5,2,3)) for (mode in c("max","closest")) {
  R <- if(src=="raw") chm else sm
  v <- mapply(function(x,y,g) pick(R,x,y,r,g,mode), t$x_as_logged, t$y_as_logged, t$gt)
  ok <- !is.na(t$k_dr) & !is.na(v)
  e <- v[ok]-t$k_dr[ok]
  cat(sprintf("%-6s r=%.1f %-8s vs Kara csv drone: n=%d  exact(<1cm)=%d  RMSE=%.2f\n", src,r,mode,sum(ok),sum(abs(e)<0.01),sqrt(mean(e^2))))
}

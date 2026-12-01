suppressPackageStartupMessages({library(terra)})
chm <- rast("<SHARED_DATA>/GitHub_Repository/Rasters/arb_chm_0.25m_clipped.tif")
t <- read.csv("<TEMP_FILE>")
fz <- read.csv("<REPO>/00_cross_site/results/0_setup/field_trees_arboretum_frozen.csv")
t <- merge(t, fz[,c("label","x_as_logged","y_as_logged")], by="label")
t <- t[!is.na(t$k_dr),]
out <- data.frame()
for (i in seq_len(nrow(t))) { x<-t$x_as_logged[i]; y<-t$y_as_logged[i]; r<-8
  w<-crop(chm,ext(x-r,x+r,y-r,y+r)); cc<-xyFromCell(w,1:ncell(w)); v<-values(w)[,1]; d<-sqrt((cc[,1]-x)^2+(cc[,2]-y)^2)
  hit <- which(abs(v-t$k_dr[i])<0.0015 & d<=r)
  near <- if(length(hit)) min(d[hit]) else NA
  # is the hit cell a local max (3x3)?
  out <- rbind(out, data.frame(label=t$label[i], gt=t$gt[i], k_dr=t$k_dr[i], our_dr=t$our_dr[i], n_hits=length(hit), nearest_hit_m=round(near,2),
     max15=round(max(v[d<=1.5],na.rm=TRUE),2), ot=t$ot[i]))
}
print(out[order(-abs(out$k_dr-out$our_dr)),], row.names=FALSE)
cat("trees whose value exists as a cell within 8 m:", sum(out$n_hits>0), "of", nrow(out), "\n")
cat("nearest-hit distance quantiles:\n"); print(quantile(out$nearest_hit_m, c(.25,.5,.75,.9,1), na.rm=TRUE))

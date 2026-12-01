suppressPackageStartupMessages({library(terra)})
base <- "<SHARED_DATA>/Arboretum Info/Rasters"
t <- read.csv("<TEMP_FILE>")
fz <- read.csv("<REPO>/00_cross_site/results/0_setup/field_trees_arboretum_frozen.csv")
t <- merge(t, fz[,c("label","x_as_logged","y_as_logged")], by="label"); t <- t[!is.na(t$k_ou),]
fs <- list.files(base, pattern="_chm_0.25m.tif$", recursive=TRUE, full.names=TRUE); print(fs)
R <- lapply(fs, rast)
out <- data.frame()
for (i in seq_len(nrow(t))) { x<-t$x_as_logged[i]; y<-t$y_as_logged[i]; best<-NA; bf<-NA; mx<-NA
  for (j in seq_along(R)) { e<-ext(R[[j]]); if (x<e[1]||x>e[2]||y<e[3]||y>e[4]) next
    w<-crop(R[[j]],ext(x-8,x+8,y-8,y+8)); cc<-xyFromCell(w,1:ncell(w)); v<-values(w)[,1]; d<-sqrt((cc[,1]-x)^2+(cc[,2]-y)^2)
    h<-which(abs(v-t$k_ou[i])<0.0015); if(length(h)){ dd<-min(d[h]); if(is.na(best)||dd<best){best<-dd; bf<-basename(dirname(fs[j]))}}
    m<-max(v[d<=1.5],na.rm=TRUE); if(is.finite(m)) mx<-max(mx,m,na.rm=TRUE) }
  out<-rbind(out,data.frame(label=t$label[i],fp=t$fp[i],gt=t$gt[i],k_ou=round(t$k_ou[i],2),our_ou=round(t$our_ou[i],2),hit_m=round(best,2),in_raster=bf,kara_max15=round(mx,2)))}
print(out[order(-abs(out$k_ou-out$our_ou)),],row.names=FALSE)
cat("hits:",sum(!is.na(out$hit_m)),"of",nrow(out),"\n")

suppressPackageStartupMessages({library(terra)})
base <- "<SHARED_DATA>/Arboretum Info/Rasters"
t <- read.csv("<TEMP_FILE>")
fz <- read.csv("<REPO>/00_cross_site/results/0_setup/field_trees_arboretum_frozen.csv")
t <- merge(t, fz[,c("label","x_as_logged","y_as_logged")], by="label"); t<-t[!is.na(t$our_ou),]
dchm <- rast("<SHARED_DATA>/GitHub_Repository/Rasters/arb_chm_0.25m_clipped.tif")
fpmap <- c("1"="1","2"="2","3"="3","5"="5","6"="6")
res<-data.frame()
for(i in seq_len(nrow(t))){ fp<-as.character(t$fp[i]); if(!fp %in% names(fpmap)) next
  r<-rast(sprintf("%s/Footprint %s/oust_F%s_chm_0.25m.tif",base,fp,fp)); x<-t$x_as_logged[i]; y<-t$y_as_logged[i]
  g<-function(R){w<-crop(R,ext(x-1.5,x+1.5,y-1.5,y+1.5)); cc<-xyFromCell(w,1:ncell(w)); v<-values(w)[,1]; d<-sqrt((cc[,1]-x)^2+(cc[,2]-y)^2); v<-v[d<=1.5]; if(all(is.na(v))) NA else max(v,na.rm=TRUE)}
  res<-rbind(res,data.frame(label=t$label[i],fp=fp,gt=t$gt[i],our_ou=t$our_ou[i],our_dr=t$our_dr[i],k_ou15=g(r),k_dr15=g(dchm)))}
res$d_ou<-res$k_ou15-res$our_ou; res$d_dr<-res$k_dr15-res$our_dr
cat("drone same rule, kara CHM - ours: median",round(median(res$d_dr,na.rm=T),3)," max abs",round(max(abs(res$d_dr),na.rm=T),3),"\n")
for(fp in unique(res$fp)){s<-res[res$fp==fp,]; cat("fp",fp,"n",nrow(s),"Ouster kara15 - ours: median",round(median(s$d_ou,na.rm=T),2),"IQR",round(IQR(s$d_ou,na.rm=T),2),"\n")}
cat("all: median",round(median(res$d_ou,na.rm=T),2),"\n")
cat("vs field, same 1.5 m rule:  kara Ouster bias",round(mean(res$k_ou15-res$gt,na.rm=T),2)," ours",round(mean(res$our_ou-res$gt),2),"\n")
fit<-lm(d_ou~gt,data=res); print(round(coef(fit),3))

# ---- Load Libraries ----
import numpy as np
import matplotlib.pyplot as plt
import xarray as xr
import cartopy
import cartopy.crs as ccrs
from PIL import Image, ImageEnhance
import xarray as xr
import matplotlib.pyplot as plt
import os

#### ------------------------------> 
### author warning: ugly code developed for a hackathon
### WARNING: this does not work right out of the box, will need some modifications for your environment
### source: "Tutorial: I see your true colors" from PACE Hackweek 2024 
#### author: c rojas, pace hackweek aug 2025


import earthaccess
auth = earthaccess.login()
# are we authenticated?
if not auth.authenticated:
    # ask for credentials and persist them in a .netrc file
    auth.login(strategy="interactive", persist=True)


### lat/lon bounding box (may not be in that order)
bbox = (-75.5, 38.0, -69.0, 42.5)

## dates where cocolithophore bloom found
dates = ("2024-06-01", "2024-06-07", "2024-06-15", "2024-06-17", "2024-06-20", "2024-06-21", "2024-06-25", "2024-06-28", 
         "2024-07-02", "2024-07-03", "2024-07-19", "2024-08-01")

#dates = ("2024-06-15") ## debug
date_num = 0

for d in dates:

    results = earthaccess.search_data(
        short_name = "PACE_OCI_L2_SFREFL",
        temporal = (d, d),
        bounding_box = bbox
    )
    
    # Create a fileset
    fileset = earthaccess.open(results);

    print(f"viz file candidates for day {d}: {fileset}\n")
    print({len(fileset)})
    len_list = len(fileset)
    
    if len(fileset) > 1:
        viz_file = fileset[1]
    else:
        viz_file = fileset[0]

  #### NOTE: use a loop like this for second round where next img or two is needed to get better sat imagery
  """
    if len(fileset) > 1:
        viz_file = fileset[1]
        do_loop = True
    else:
        print("skipping viz_file declaration...")
        do_loop = False
  """

    print(f"viz file being used: {viz_file}\n")
    
    for i in fileset:
        nav = xr.open_dataset(viz_file, group="navigation_data")
        nav = nav.set_coords(("longitude","latitude"))
        wave = xr.open_dataset(viz_file, group="sensor_band_parameters")
        wave = wave.set_coords(("wavelength_3d"))
        ds = xr.open_dataset(viz_file, group="geophysical_data")
        dataset = xr.merge((ds["rhos"], nav, wave))
        
        #%% Subset to speed things up a bit
        rhos_box = dataset.where((
                (dataset["latitude"] > 38.0)
                & (dataset["latitude"] < 42.5)
                & (dataset["longitude"] > -75.5)
                & (dataset["longitude"] < -69.0)),
            drop = True)
        
        #    index += 1
        
        # This section includes code from https://pacehackweek.github.io/pace-2024/presentations/hackweek/satdata_visualization.html
        
        # OCI True Color 1 band -min/max adjusted
        vmin = 0.01
        vmax = 1.04 # Above 1 because whites can be higher than 1
        #---- 
        
        #### setting up band combos to be used for viz!
        
        BAND_COMBOS = np.array([
            [640, 555, 465],
            [645, 560, 470], ## "MODIS for ocean color"
            [682, 445, 530], ## ^ but specifically for cocolithophores 
            [555, 490, 445], ## from cait:Enhanced RGB... use "green" band for red to enhance contrast
            [550, 440, 351], ## from Ryan V
        ])
        
    
        #### BAND COMBO FOR LOOP !!!!
        index = 0
        #for b in BAND_COMBOS:
        for i, val in enumerate(BAND_COMBOS):
            print(f"index: {i}, value: {val}")
            print(f"red value: {val[0]}")
            print(f"green value: {val[1]}")
            print(f"blue value: {val[2]}")
            
            #### TODO
            #### make dynamic variables for plot titles AND for file names
            #band_combo_title = "RGB Composite (640, 555, 465 nm)"
            #band_combo_filename = "640_555_465"
    
            
            rhos_red = rhos_box["rhos"].sel(wavelength_3d=val[0])  # Red channel at 645 nm
            rhos_green = rhos_box["rhos"].sel(wavelength_3d=val[1])  # Green channel at 555 nm
            rhos_blue = rhos_box["rhos"].sel(wavelength_3d=val[2])  # Blue channel at 465 nm
            
            red = np.log(rhos_red/0.01)/np.log(1/0.01)
            green = np.log(rhos_green/0.01)/np.log(1/0.01)
            blue = np.log(rhos_blue/0.01)/np.log(1/0.01)
            red = red.clip(min=vmin, max=vmax)
            green = green.clip(min=vmin, max=vmax)
            blue = blue.clip(min=vmin, max=vmax)
            
            rgb = np.stack([red, green, blue], axis=-1)
            rgb = (rgb - np.nanmin(rgb)) / (np.nanmax(rgb) - np.nanmin(rgb))
            
            # Extract the longitude and latitude values for plotting
            lon = rhos_box["longitude"].values
            lat = rhos_box["latitude"].values
            
            # Plot the true color image using Cartopy and Matplotlib
            plt.figure(figsize=(10, 6))
            ax = plt.axes(projection=cartopy.crs.PlateCarree())  # Set up the map projection
            gl = ax.gridlines(draw_labels=True)  # Add gridlines with labels
            gl.top_labels = False  # Hide top labels
            gl.right_labels = False  # Hide right labels
            gl.xlines = False  # Hide x-axis lines
            gl.ylines = False  # Hide y-axis lines
            gl.xlabel_style = {'size': 10}  # Customize label style
            gl.ylabel_style = {'size': 10}  # Customize label style
            
            # Add state boundaries and coastlines
            ax.add_feature(cartopy.feature.STATES, linewidth=0.5)
            ax.coastlines()

            print(f"-------> {viz_file} image generated, now enhancing ,,,\n")
            
            # ---- Crop the image to preferred location ----
            # Plot the RGB composite using pcolormesh and adjust brightness
            #plt.pcolormesh(lon, lat, np.clip(rgb * 1.5, 0, 1), shading='auto')  # brighten with *1.5
            contrast=0.3
            plt.pcolormesh(lon, lat, rgb, shading='auto')
            plt.xlabel("Longitude")  # Label the x-axis
            plt.ylabel("Latitude")   # Label the y-axis
            plt.title(f"RGB Composite ({val[0]}, {val[1]}, {val[2]} nm)")  # Title the plot
            plt.xlim(-75.5, -69.0)  # Set longitude limits (cropping the region)
            plt.ylim(38.0, 42.5)    # Set latitude limits (cropping the region)
            #plt.title('')  # Remove redundant title
            #save_dir = "./"
            index += 1
            date_num += 1
            print(f"{d}_{date_num}_{val[0]}_{val[1]}_{val[2]}_{index}.png")
            filename = f"{d}_{date_num}_{val[0]}_{val[1]}_{val[2]}_{index}.png"
            full_path = os.path.join(save_dir, filename)
            plt.savefig(filename)
            print(f"-------> Plot successfully saved to: {full_path}\n")
            #plt.show()  # Display the plot
        
        # plt.savefig(f"{}.png") 
        ## date, wavelengths .png 

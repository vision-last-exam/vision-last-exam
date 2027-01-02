Egg LSCI sexing images dataset
Images of egg blood vessels with sex ground-truth.

Dataset belong to BioPhotonics Lab, California Institute of Technology.

Related publication is S. Mahler et al: Exploring non-invasive sexing of early chick embryos in intact eggs using Laser Speckle Contrast Imaging (LSCI) and Deep Neural Network (DNN [https://doi.org/10.1101/2025.04.17.649355]

 
Contact Info: Simon Mahler smahler@stevens.edu for any question or comment.

-------------------------------------------------
Instructions: 
The dataset is divided in two major folder:
HH19 and HH25. 
Folder HH19 corresponds to images recorded between day2.5 and day3.5 of incubation. 
Folder HH25 corresponds to images recorded between day3.5 and day4.5 of incubation. 
There could be multiple images per egg in each folder. 
Each folder also contain a subfolder names "Lower_quality" which contain lower quality images. 

In each folder, you can find the ground truth of the image (male or female) in the file named "GT_lavels_eggs" as CSV (textlist) or MAT (MATLAB mat data) format.

 For the CSV, each column corresponds to
Img_ID	GT  Egg	  Grade Real_ID	Stage

Column 1: Img_ID= the ID number of the specific image
Column 2: GT= 	  ground-truth label (0: Male, 1: Female)
Column 3: Egg= 	  the egg ID to which the image came from
Column 4: Grade=  grade (between 0 to 5) of the image quality, 0: poor - 5: perfect
Column 5: Real_ID= realization ID of the image taken for an eggs (some egg having up to 3 images per stage)
Column 6: Stage= Stage at which the image was taken (either around HH19 or around HH25)

GT for Male=0 - GT for Female=0


import {Camera,CameraSource,CameraResultType,CameraDirection} from '@capacitor/camera';
export async function nativePhoto(){const result=await Camera.getPhoto({source:CameraSource.Camera,resultType:CameraResultType.Uri,direction:CameraDirection.Rear,quality:92,allowEditing:false,width:1800,height:1800,saveToGallery:false});return result.webPath;}

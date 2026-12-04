from fastapi import APIRouter, HTTPException, Depends, UploadFile
import string
import random
from utils.cache import TLLRedis
from schemas.response import ResultModel, LoginedModel, UserModel, UpdatedAvatarModel
from schemas.request import LoginModel, UpdateUsernameModel, UpdatePasswordModel
from google.protobuf.json_format import MessageToDict
import grpc
from services.protos import user_pb2, user_pb2_grpc
from utils.auth import AuthHandler
from services.user import UserServiceClient

router = APIRouter(prefix='/user', tags=['用户'])

# 短信发送器延迟初始化：环境变量没配时不影响项目启动，
# 只有实际调用 /smscode 接口时才报错。
_sms_sender = None
tll_redis = TLLRedis()
auth_handler = AuthHandler()
user_service_client = UserServiceClient()

def get_sms_sender():
    global _sms_sender
    if _sms_sender is None:
        _sms_sender = AliyunSMSSender()
    return _sms_sender


@router.get('/list')
async def get_user_list():
    return {'message': 'user list'}


@router.get('/smscode/{mobile}', response_model=ResultModel)
async def get_smscode(mobile: str):
    code = "".join(random.sample(string.digits, 4))
    # await (await get_sms_sender()).send_code(mobile, code)
    # await tll_redis.set(mobile, code)
    await tll_redis.set_sms_code(mobile, code)
    print('code:', code)
    return ResultModel(data={'code': code})

@router.post('/login')
async def login(data: LoginModel):
    mobile = data.mobile
    code = data.code
    cached_code = await tll_redis.get_sms_code(mobile)
    if code != cached_code:
        raise HTTPException(status_code=400, detail='验证码错误！')
    # async with grpc.aio.insecure_channel('127.0.0.1:5001') as channel:
    #     stub = user_pb2_grpc.UserStub(channel)
    #     request = user_pb2.MobileRequest()
    #     request.mobile = mobile
    #     response = await stub.GetOrCreateUserByMobile(request)
    #     user = MessageToDict(response.user)
    #     tokens = auth_handler.encode_login_token(user['id'])
    #     return {
    #         'user': user,
    #         'access_token': tokens['access_token'],
    #         'refresh_token': tokens['refresh_token']
    #     }
    user = await user_service_client.get_or_create_by_mobile(mobile)
    tokens = auth_handler.encode_login_token(user.id)
    return {
        'user': MessageToDict(user),
        'access_token': tokens['access_token'],
        'refresh_token': tokens['refresh_token']
    }
        
@router.get('/access/token')
async def access_token_view(user_id: int = Depends(auth_handler.auth_access_dependency)):
    return {"detail": "accesstoken验证成功！", 'user_id': user_id}


@router.get('/refresh/token')
async def refresh_token_view(user_id: int = Depends(auth_handler.auth_refresh_dependency)):
    access_token = auth_handler.encode_update_token(user_id)
    return access_token

@router.put('/update/username', response_model=ResultModel)
async def update_username(data: UpdateUsernameModel,user_id: int=Depends(auth_handler.auth_access_dependency)):
    username = data.username
    # async with grpc.aio.insecure_channel('127.0.0.1:5001') as channel:
    #     stub = user_pb2_grpc.UserStub(channel)
    #     request = user_pb2.UsernameRequest(username=username, id=int(user_id))
    #     try:
    #         await stub.UpdateUsername(request)
    #     except grpc.RpcError as e:
    #         print(e.code())
    #         print(e.details())
    #         raise HTTPException(status_code=400, detail=e.details())
    #     return ResultModel()
    await user_service_client.update_username(user_id, username)
    return ResultModel()

@router.put('/update/password', response_model=ResultModel)
async def update_password(data: UpdatePasswordModel,user_id: int=Depends(auth_handler.auth_access_dependency)):
    password = data.password
    await user_service_client.update_password(user_id, password)
    return ResultModel()


@router.post('/update/avatar', response_model=UpdatedAvatarModel)
async def update_avatar(
        file: UploadFile,
        user_id: int=Depends(auth_handler.auth_access_dependency)
):
    file_url = await oss_upload_image(file)
    if file_url:
        await user_service_client.update_avatar(user_id, file_url)
        return {'file_url': file_url}
    else:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail='头像上传失败！')


# 产品设计：当前登录的用户，不能查看其他用户的信息
@router.get('/mine', response_model=UserModel)
async def get_mine_info(user_id: int=Depends(auth_handler.auth_access_dependency)):
    user = user_service_client.get_user_by_id(user_id)
    return user
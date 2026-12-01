from utils.single import SingletonMeta
import grpc
from services.protos import user_pb2, user_pb2_grpc

class UserStub:
    def __init__(self):
        self.user_service_address = '127.0.0.1:5001'
        
    async def __aenter__(self):
        self.channel = grpc.aio.insecure_channel(self.user_service_address)
        self.stub = user_pb2_grpc.UserStub(self.channel)
        return self.stub

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.channel.close()

class UserServiceClient(metaclass=SingletonMeta):
    def __init__(self):
        self.channel = grpc.aio.insecure_channel('127.0.0.1:5001')
        
    async def get_or_create_by_mobile(self, mobile: str):
        async with UserStub() as stub:
            request = user_pb2.MobileRequest(mobile=mobile)
            response = await stub.GetOrCreateUserByMobile(request)
            return response.user
        
    async def update_username(self, user_id: int, username: str):
        async with UserStub() as stub:
            request = user_pb2.UsernameRequest(id=user_id, username=username)
            response = await stub.UpdateUsername(request)
            return response
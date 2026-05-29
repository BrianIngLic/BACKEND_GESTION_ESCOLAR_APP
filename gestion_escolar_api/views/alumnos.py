from django.db.models import *
from django.db import transaction
from gestion_escolar_api.models import Alumnos
from gestion_escolar_api.serializers import UserSerializer
from gestion_escolar_api.serializers import *
from gestion_escolar_api.models import *
from rest_framework import permissions
from rest_framework import generics
from rest_framework import status
from rest_framework.response import Response
from django.contrib.auth.models import Group
import json
from django.shortcuts import get_object_or_404


class AlumnoAll(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    def get(self, request, *args, **kwargs):
        alumnos = Alumnos.objects.filter(user__is_active=1).order_by("id")
        lista=AlumnosSerializer(alumnos,many=True).data
        for alumno in lista:
            if isinstance(alumno, dict) and "materias_array" in alumno:
                try:
                    alumno["materias_array"] = json.loads(alumno["materias_array"])
                except Exception:
                    alumno["materias_array"] = []
        return Response(lista,200)
    
class AlumnoView(generics.CreateAPIView):
    def get_permissions(self):
        if self.request.method in ['GET', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return []  # POST no requiere autenticación
        
    #Obtener un alumno específico por su ID
    def get(self, request, *args, **kwargs):
        alumno = Alumnos.objects.filter(id=request.GET.get("id"), user__is_active=1).first()
        if not alumno:
            return Response({"message": "Alumno no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        serializer = AlumnosSerializer(alumno)
        return Response(serializer.data, status=status.HTTP_200_OK)
        
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        # Serializamos los datos del alumno para volverlo de nuevo JSON
        user = UserSerializer(data=request.data)

        if user.is_valid():
            #Grab user data
            role = request.data['rol']
            first_name = request.data['first_name']
            last_name = request.data['last_name']
            email = request.data['email']
            password = request.data['password']

            #Valida si existe el usuario o bien el email registrado
            existing_user = User.objects.filter(email=email).first()

            if existing_user:
                return Response({"message":"Nombre de usuario "+email+", ya existe"},400)    

            user = User.objects.create( username = email,
                                        email = email,
                                        first_name = first_name,
                                        last_name = last_name,
                                        is_active = 1)


            user.save()
            #Cifrar la contraseña
            user.set_password(password)
            user.save()

            #Asignar el rol al usuario a la tabla de grupos
            group, created = Group.objects.get_or_create(name=role)
            group.user_set.add(user)
            user.save()
                
                
           

                
            #Almacenar los datos adicionales del alumno en la tabla de alumnos
            alumno = Alumnos.objects.create(user=user,
                                            clave_alumno= request.data["clave_alumno"],
                                            fecha_nacimiento= request.data["fecha_nacimiento"],
                                            telefono= request.data["telefono"],
                                            curp=request.data["curp"],
                                            carreras= request.data["carreras"],
                                            direccion= request.data["direccion"],
                                            sexo= request.data["sexo"],
                                            materias_array=json.dumps(request.data["materias_array"]))
            alumno.save()

            return Response({"Alumno creado ID": alumno.id }, 201)
        return Response(user.errors, status=status.HTTP_400_BAD_REQUEST)
    
    # Actualizar datos del alumno
    @transaction.atomic
    def put(self, request, *args, **kwargs):
        alumno = Alumnos.objects.filter(id=request.data["id"], user__is_active=1).first()
        if not alumno:
            return Response({"message": "Alumno no encontrado"}, status=status.HTTP_404_NOT_FOUND)

        user = alumno.user
        # Actualizar campos del usuario
        user.first_name = request.data["first_name"]
        user.last_name = request.data["last_name"]
        #Guardamos los cambios del usuario no es necesario actualizar la contraseña
        user.save()

        # Actualizar campos del alumno
        alumno.clave_alumno = request.data["clave_alumno"]
        alumno.fecha_nacimiento = request.data["fecha_nacimiento"]
        alumno.telefono = request.data["telefono"]
        alumno.curp = request.data["curp"].upper()
        alumno.carreras = request.data["carreras"]
        alumno.direccion = request.data["direccion"]
        alumno.sexo = request.data["sexo"]
        alumno.save()
        alumno.materias_array = json.dumps(request.data["materias_array"])
        alumno.save()

        return Response({"message": "Alumno actualizado correctamente"}, status=status.HTTP_200_OK)

    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        alumno = get_object_or_404(Alumnos, id=request.GET.get("id"))
        try:
            alumno.user.delete()
            return Response({"details":"Alumno eliminado"},200)
        except Exception as e:
            return Response({"details":"Error al eliminar alumno"},400)    
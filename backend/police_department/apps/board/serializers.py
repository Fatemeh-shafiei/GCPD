from rest_framework import serializers
from .models import Board, BoardItem, BoardItemConnection
from django.contrib.auth import get_user_model

User = get_user_model()





class BoardItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = BoardItem
        fields = ['id', 'board', 'item_type', 'title', 'description', 'related_evidence', 'related_person']

class BoardItemConnectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BoardItemConnection
        fields = ['id', 'board', 'from_item', 'to_item']

class BoardSerializer(serializers.ModelSerializer):
    items = BoardItemSerializer(many=True, read_only=True)
    connections = BoardItemConnectionSerializer(many=True, read_only=True, source='item_connections')

    class Meta:
        model = Board
        fields = ['id', 'case', 'detective', 'title', 'is_active', 'created_at', 'updated_at', 'items', 'connections']
        read_only_fields = fields
    
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        detective = instance.detective  # now uses the model property
        representation['detective'] = {
            'id': detective.id,
            'username': detective.username,
            'first_name': detective.first_name,
            'last_name': detective.last_name,
        } if detective else None
        return representation
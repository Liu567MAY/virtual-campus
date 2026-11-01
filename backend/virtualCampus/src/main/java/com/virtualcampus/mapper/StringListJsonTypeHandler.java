package com.virtualcampus.mapper;

import java.sql.CallableStatement;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;

import org.apache.ibatis.type.BaseTypeHandler;
import org.apache.ibatis.type.JdbcType;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

public class StringListJsonTypeHandler extends BaseTypeHandler<List<String>> {

    private static final ObjectMapper OBJECT_MAPPER = new ObjectMapper();

    @Override
    public void setNonNullParameter(PreparedStatement statement, int index, List<String> values, JdbcType jdbcType)
            throws SQLException {
        try {
            statement.setString(index, OBJECT_MAPPER.writeValueAsString(values));
        } catch (JsonProcessingException exception) {
            throw new SQLException("Cannot serialize interests JSON", exception);
        }
    }

    @Override
    public List<String> getNullableResult(ResultSet resultSet, String columnName) throws SQLException {
        return parse(resultSet.getString(columnName));
    }

    @Override
    public List<String> getNullableResult(ResultSet resultSet, int columnIndex) throws SQLException {
        return parse(resultSet.getString(columnIndex));
    }

    @Override
    public List<String> getNullableResult(CallableStatement statement, int columnIndex) throws SQLException {
        return parse(statement.getString(columnIndex));
    }

    private List<String> parse(String json) throws SQLException {
        if (json == null) {
            return null;
        }
        try {
            JsonNode root = OBJECT_MAPPER.readTree(json);
            if (root == null || !root.isArray()) {
                throw new SQLException("interests JSON must be an array");
            }
            List<String> values = new ArrayList<>(root.size());
            for (JsonNode item : root) {
                if (!item.isTextual()) {
                    throw new SQLException("interests JSON must contain only strings");
                }
                values.add(item.textValue());
            }
            return values;
        } catch (JsonProcessingException exception) {
            throw new SQLException("Cannot parse interests JSON", exception);
        }
    }
}
